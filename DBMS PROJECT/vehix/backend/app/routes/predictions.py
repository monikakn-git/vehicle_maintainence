"""Predictive diagnostics routes backed by the trained failure model."""
import json
import math
from datetime import datetime, date, timedelta
from flask import Blueprint, current_app, request, jsonify
from flask_jwt_extended import jwt_required
from sqlalchemy import func
from app.extensions import db
from app.failure_model import (
    build_feature_values,
    generate_synthetic_demo_predictions,
    load_model_artifact,
    model_status,
    predict_failure_probability,
    train_failure_model,
    train_synthetic_failure_model,
)
from app.models import (
    Vehicle, Owner, Component, PartReplacement,
    FailurePrediction, VehicleUsage, ServiceRecord, InspectionOutcome
)
from app.auth import can_access_vehicle, get_current_user, require_roles, log_action

predictions_bp = Blueprint('predictions', __name__)

def compute_risk_score(vehicle: Vehicle, component: Component, input_data=None, artifact=None) -> dict:
    """Return a trained-model failure estimate and the features used for it."""
    artifact = artifact or load_model_artifact()
    if artifact is None:
        raise ValueError('Train the failure model before running an assessment.')

    today = date.today()
    if input_data is None:
        latest_replacement = PartReplacement.query.filter_by(
            vehicle_id=vehicle.id, component_id=component.id
        ).order_by(PartReplacement.replacement_date.desc(), PartReplacement.id.desc()).first()
        recent_usage = db.session.query(func.sum(VehicleUsage.distance_traveled)).filter(
            VehicleUsage.vehicle_id == vehicle.id,
            VehicleUsage.recorded_date >= today - timedelta(days=30),
        ).scalar() or 0
        recent_usage_count = VehicleUsage.query.filter(
            VehicleUsage.vehicle_id == vehicle.id,
            VehicleUsage.recorded_date >= today - timedelta(days=30),
        ).count()
        input_data = {
            'odometer': vehicle.current_odometer,
            'last_service_km': latest_replacement.odometer_reading if latest_replacement else None,
            'last_service_date': latest_replacement.replacement_date if latest_replacement else None,
            'previous_failures': PartReplacement.query.filter_by(
                vehicle_id=vehicle.id,
                component_id=component.id,
                reason='FAILURE',
            ).count(),
            'average_daily_km': float(recent_usage) / 30 if recent_usage_count else None,
        }

    features = build_feature_values(
        vehicle=vehicle,
        component=component,
        odometer=input_data['odometer'],
        last_service_km=input_data.get('last_service_km'),
        last_service_date=input_data.get('last_service_date'),
        previous_failures=input_data.get('previous_failures', 0),
        average_daily_km=input_data.get('average_daily_km', 0),
        as_of=today,
    )
    probability = predict_failure_probability(artifact, features)
    score = round(probability * 100, 2)
    if score >= 75:
        risk_category = 'CRITICAL'
        action, window = f'Arrange an immediate inspection of {component.name}.', 'Within 48 hours'
    elif score >= 50:
        risk_category = 'HIGH'
        action, window = f'Schedule an inspection of {component.name} within 7–14 days.', 'Within 2 weeks'
    elif score >= 25:
        risk_category = 'MODERATE'
        action, window = f'Plan an inspection of {component.name} within 30 days.', 'Within 30 days'
    else:
        risk_category = 'LOW'
        action, window = f'Continue routine checks for {component.name}.', 'Next scheduled service'

    factors = [
        f'Odometer: {input_data["odometer"]:,} km',
        'Previous component failures: '
        f'{input_data.get("previous_failures") if input_data.get("previous_failures") is not None else "Not provided"}',
        'Average daily use: '
        f'{input_data["average_daily_km"]:.1f} km'
        if input_data.get('average_daily_km') is not None
        else 'Average daily use: Not provided',
    ]
    if input_data.get('last_service_km') is not None:
        factors.append(f'Last service odometer: {input_data["last_service_km"]:,} km')
    if input_data.get('last_service_date'):
        factors.append(f'Last service date: {input_data["last_service_date"].isoformat()}')

    last_service_date = input_data.get('last_service_date')
    last_service_km = input_data.get('last_service_km')
    return {
        'score': score,
        'probability': probability,
        'risk_category': risk_category,
        'factors': factors,
        'last_service_date': last_service_date.isoformat() if last_service_date else None,
        'last_service_km': last_service_km,
        'km_since_last': (
            max(0, input_data['odometer'] - last_service_km) if last_service_km is not None else None
        ),
        'days_since_last': (
            max(0, (today - last_service_date).days) if last_service_date else None
        ),
        'recommended_action': action,
        'suggested_window': window,
        'data_sufficient': bool(
            last_service_km is not None
            or last_service_date
            or input_data.get('previous_failures') is not None
            or input_data.get('average_daily_km') is not None
        ),
        'features_used': {
            name: (None if math.isnan(value) else value)
            for name, value in zip(artifact['feature_names'], features)
        },
        'model_version': artifact['metadata']['model_version'],
        'score_note': (
            (
                'Prototype estimate. Its labels are based on assumed patterns and are '
                'not validated against real vehicle outcomes.'
            )
            if artifact['metadata'].get('synthetic')
            else (
                'Estimated probability of a repair-needed component inspection, based on '
                f'{artifact["metadata"]["sample_count"]:,} recorded inspection outcomes.'
            )
        ),
    }


def run_assessment_for_vehicle(vehicle_id, artifact=None):
    """Run the trained model for each active component and save current results."""
    vehicle = Vehicle.query.get(vehicle_id)
    if not vehicle:
        return []
    artifact = artifact or load_model_artifact()
    if artifact is None:
        raise ValueError('Train the failure model before running an assessment.')

    # Mark old predictions as not current
    FailurePrediction.query.filter_by(vehicle_id=vehicle_id, is_current=True).update({'is_current': False})
    db.session.flush()

    components = Component.query.filter_by(is_active=True).all()
    results = []

    for component in components:
        result = compute_risk_score(vehicle, component, artifact=artifact)
        prediction = FailurePrediction(
            vehicle_id=vehicle_id,
            component_id=component.id,
            risk_category=result['risk_category'],
            risk_score=result['score'],
            contributing_factors=json.dumps(result['factors']),
            last_service_date=datetime.fromisoformat(result['last_service_date']).date()
                if result['last_service_date'] else None,
            last_service_km=result['last_service_km'],
            km_since_last_service=result['km_since_last'],
            days_since_last_service=result['days_since_last'],
            recommended_action=result['recommended_action'],
            suggested_service_window=result['suggested_window'],
            data_sufficient=result['data_sufficient'],
            assessment_method='DATABASE_TRAINED_RF_V3',
            model_version=result['model_version'],
            is_current=True,
        )
        db.session.add(prediction)
        results.append(prediction)

    db.session.flush()
    return results


# ─── Routes ───────────────────────────────────────────────────────────────────

@predictions_bp.route('', methods=['GET'])
@jwt_required()
def list_predictions():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    risk_cat = request.args.get('risk', '')
    vehicle_id = request.args.get('vehicle_id', type=int)
    component_id = request.args.get('component_id', type=int)
    current_only = request.args.get('current', 'true').lower() == 'true'

    query = FailurePrediction.query
    if current_only:
        query = query.filter_by(is_current=True)
    if risk_cat:
        query = query.filter_by(risk_category=risk_cat)
    if vehicle_id:
        query = query.filter_by(vehicle_id=vehicle_id)
    if component_id:
        query = query.filter_by(component_id=component_id)
    user = get_current_user()
    if user and user.role == 'VEHICLE_OWNER':
        owned_vehicle_ids = db.session.query(Vehicle.id).join(
            Owner, Vehicle.owner_id == Owner.id
        ).filter(Owner.user_id == user.id)
        query = query.filter(FailurePrediction.vehicle_id.in_(owned_vehicle_ids))

    paged = query.order_by(
        FailurePrediction.risk_score.desc(),
        FailurePrediction.assessed_at.desc()
    ).paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        'items': [p.to_dict() for p in paged.items],
        'predictions': [p.to_dict() for p in paged.items],
        'total': paged.total,
        'pages': paged.pages,
        'page': paged.page,
    }), 200


@predictions_bp.route('/<int:prediction_id>', methods=['GET'])
@jwt_required()
def get_prediction(prediction_id):
    pred = FailurePrediction.query.get_or_404(prediction_id)
    if not can_access_vehicle(get_current_user(), pred.vehicle):
        return jsonify({'error': 'You do not have access to this vehicle.'}), 403
    return jsonify(pred.to_dict()), 200


@predictions_bp.route('/model-status', methods=['GET'])
@jwt_required()
def get_model_status():
    return jsonify(model_status()), 200


@predictions_bp.route('/demo-test', methods=['POST'])
@jwt_required()
def run_demo_test():
    artifact = load_model_artifact()
    if artifact is None:
        return jsonify({'error': 'Train a model before running the demo test set.'}), 409

    return jsonify({
        'model_version': artifact['metadata']['model_version'],
        'model_is_synthetic': artifact['metadata']['synthetic'],
        'source': 'Generated in-memory test examples; nothing is saved to vehicle records.',
        'results': generate_synthetic_demo_predictions(artifact),
    }), 200


@predictions_bp.route('/train', methods=['POST'])
@jwt_required()
@require_roles('ADMIN', 'SERVICE_MANAGER')
def train_model():
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict):
        return jsonify({'error': 'A JSON request body must be an object.'}), 400
    source = data.get('source', 'recorded')
    if source not in ('recorded', 'synthetic'):
        return jsonify({'error': 'source must be recorded or demo.'}), 400
    if source == 'synthetic' and current_app.config.get('ENVIRONMENT') == 'production':
        return jsonify({'error': 'Demo model training is disabled in production.'}), 403

    try:
        metadata = (
            train_synthetic_failure_model()
            if source == 'synthetic'
            else train_failure_model()
        )
    except ValueError as error:
        return jsonify({'error': str(error)}), 422

    log_action(
        'TRAIN',
        'PREDICTION_MODEL',
        None,
        f"Trained {metadata['model_version']} on {metadata['sample_count']} "
        f"{metadata['training_data_source']}",
    )
    db.session.commit()
    return jsonify({'trained': True, **metadata}), 200


@predictions_bp.route('/inspection-outcomes', methods=['POST'])
@jwt_required()
@require_roles('ADMIN', 'FLEET_MANAGER', 'SERVICE_MANAGER', 'MECHANIC')
def record_inspection_outcome():
    """Save an actual inspection label for future model training."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({'error': 'A JSON request body is required.'}), 400

    vehicle_id = data.get('vehicle_id')
    component_id = data.get('component_id')
    if not vehicle_id or not component_id:
        return jsonify({'error': 'vehicle_id and component_id are required.'}), 400

    vehicle = Vehicle.query.get_or_404(vehicle_id)
    component = Component.query.filter_by(id=component_id, is_active=True).first()
    if not component:
        return jsonify({'error': 'Component not found or inactive.'}), 404

    odometer = data.get('odometer')
    if isinstance(odometer, bool):
        return jsonify({'error': 'odometer must be a non-negative whole number.'}), 400
    try:
        odometer_number = float(odometer)
    except (TypeError, ValueError):
        return jsonify({'error': 'odometer must be a non-negative whole number.'}), 400
    if not math.isfinite(odometer_number) or not odometer_number.is_integer() or odometer_number < 0:
        return jsonify({'error': 'odometer must be a non-negative whole number.'}), 400
    odometer_value = int(odometer_number)

    raw_date = data.get('inspection_date')
    try:
        inspection_date = date.fromisoformat(raw_date)
    except (TypeError, ValueError):
        return jsonify({'error': 'inspection_date must be a valid YYYY-MM-DD date.'}), 400
    if inspection_date > date.today():
        return jsonify({'error': 'inspection_date cannot be in the future.'}), 400

    condition = data.get('condition')
    valid_conditions = ('GOOD', 'FAIR', 'POOR', 'CRITICAL', 'REPLACED')
    if condition not in valid_conditions:
        return jsonify({'error': 'condition must be GOOD, FAIR, POOR, CRITICAL, or REPLACED.'}), 400
    risk_level = data.get('risk_level')
    if risk_level is not None:
        if not isinstance(risk_level, str) or risk_level.strip().upper() not in ('LOW', 'MEDIUM', 'HIGH'):
            return jsonify({'error': 'risk_level must be LOW, MEDIUM, or HIGH.'}), 400
        risk_level = risk_level.strip().upper()
    finding = data.get('finding') or ''
    action_taken = data.get('action_taken') or ''
    if not isinstance(finding, str) or not isinstance(action_taken, str):
        return jsonify({'error': 'finding and action_taken must be text.'}), 400

    inspected_at = datetime.combine(inspection_date, datetime.min.time())
    service_record = ServiceRecord(
        vehicle_id=vehicle.id,
        service_type='INSPECTION',
        reported_problem='Component condition inspection',
        inspection_findings=finding.strip(),
        work_performed='Inspection outcome recorded',
        start_date=inspected_at,
        completion_date=inspected_at,
        odometer_reading=odometer_value,
        status='COMPLETED',
    )
    db.session.add(service_record)
    db.session.flush()
    outcome = InspectionOutcome(
        service_record_id=service_record.id,
        vehicle_id=vehicle.id,
        component_id=component.id,
        inspection_date=inspection_date,
        condition=condition,
        risk_level=risk_level,
        finding=finding.strip(),
        action_taken=action_taken.strip(),
        follow_up_required=bool(data.get('follow_up_required', False)),
        inspector=get_current_user().full_name,
    )
    db.session.add(outcome)
    if odometer_value > (vehicle.current_odometer or 0):
        vehicle.current_odometer = odometer_value
    db.session.flush()
    log_action(
        'RECORD_INSPECTION',
        'INSPECTION_OUTCOME',
        outcome.id,
        f'Recorded {condition} inspection for {vehicle.registration_number}: {component.name}',
    )
    db.session.commit()
    return jsonify({
        **outcome.to_dict(),
        'service_record_id': service_record.id,
    }), 201


@predictions_bp.route('/assess', methods=['POST'])
@predictions_bp.route('/assess/<int:vehicle_id>', methods=['POST'])
@jwt_required()
@require_roles('ADMIN', 'FLEET_MANAGER', 'SERVICE_MANAGER')
def assess_vehicle(vehicle_id=None):
    """Run a full risk assessment for a vehicle."""
    data = request.get_json(silent=True) or {}
    if vehicle_id is None:
        vehicle_id = data.get('vehicle_id')
        if not vehicle_id:
            return jsonify({'error': 'vehicle_id is required'}), 400

    vehicle = Vehicle.query.get_or_404(vehicle_id)
    artifact = load_model_artifact()
    if artifact is None:
        return jsonify({'error': 'Train the failure model before running an assessment.'}), 409
    results = run_assessment_for_vehicle(vehicle_id, artifact)

    # Generate alerts for high-risk findings
    from app.models import Alert
    for pred in results:
        if pred.risk_category in ('HIGH', 'CRITICAL'):
            dedup = f'RISK_{vehicle_id}_{pred.component_id}'
            existing = Alert.query.filter_by(dedup_key=dedup, is_resolved=False).first()
            if not existing:
                alert = Alert(
                    vehicle_id=vehicle_id,
                    alert_type='HIGH_RISK_COMPONENT',
                    severity='CRITICAL' if pred.risk_category == 'CRITICAL' else 'WARNING',
                    title=f'{pred.risk_category} Risk: {pred.component.name}',
                    message=pred.recommended_action,
                    related_entity_type='PREDICTION',
                    related_entity_id=pred.id,
                    dedup_key=dedup,
                )
                db.session.add(alert)

    log_action('ASSESS', 'VEHICLE', vehicle_id, f'Risk assessment for {vehicle.registration_number}')
    db.session.commit()

    current_preds = FailurePrediction.query.filter_by(vehicle_id=vehicle_id, is_current=True).all()
    resp = {
        'vehicle_id': vehicle_id,
        'vehicle_reg': vehicle.registration_number,
        'assessed_at': datetime.now().isoformat(),
        'total_components': len(current_preds),
        'predictions': [p.to_dict() for p in current_preds],
        'summary': {
            'critical': sum(1 for p in current_preds if p.risk_category == 'CRITICAL'),
            'high': sum(1 for p in current_preds if p.risk_category == 'HIGH'),
            'moderate': sum(1 for p in current_preds if p.risk_category == 'MODERATE'),
            'low': sum(1 for p in current_preds if p.risk_category == 'LOW'),
        }
    }
    target_comp_id = data.get('component_id')
    if target_comp_id:
        target_pred = next((p for p in current_preds if str(p.component_id) == str(target_comp_id)), None)
        if target_pred:
            td = target_pred.to_dict()
            resp.update({
                'risk_score': td.get('risk_score'),
                'risk_category': td.get('risk_category'),
                'recommended_action': td.get('recommended_action'),
                'component_id': target_pred.component_id,
                'component_name': td.get('component_name'),
            })
    return jsonify(resp), 200


@predictions_bp.route('/assess-all', methods=['POST'])
@jwt_required()
@require_roles('ADMIN', 'FLEET_MANAGER')
def assess_all_vehicles():
    """Run risk assessment for all active vehicles."""
    artifact = load_model_artifact()
    if artifact is None:
        return jsonify({'error': 'Train the failure model before running an assessment.'}), 409
    vehicles = Vehicle.query.filter_by(status='ACTIVE').all()
    total_processed = 0
    total_high_risk = 0

    for vehicle in vehicles:
        results = run_assessment_for_vehicle(vehicle.id, artifact)
        total_processed += 1
        total_high_risk += sum(1 for r in results if r.risk_category in ('HIGH', 'CRITICAL'))

    db.session.commit()
    return jsonify({
        'vehicles_processed': total_processed,
        'high_risk_findings': total_high_risk,
        'assessed_at': datetime.now().isoformat(),
    }), 200


@predictions_bp.route('/infer', methods=['POST'])
@jwt_required()
@require_roles('ADMIN', 'FLEET_MANAGER', 'SERVICE_MANAGER', 'MECHANIC', 'VEHICLE_OWNER')
def infer_vehicle_risk():
    """Assess one component using the vehicle and maintenance data submitted by the user."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({'error': 'A JSON request body is required.'}), 400

    vehicle_id = data.get('vehicle_id')
    component_id = data.get('component_id')
    if not vehicle_id or not component_id:
        return jsonify({'error': 'vehicle_id and component_id are required.'}), 400

    vehicle = Vehicle.query.get_or_404(vehicle_id)
    if not can_access_vehicle(get_current_user(), vehicle):
        return jsonify({'error': 'You do not have access to this vehicle.'}), 403
    component = Component.query.filter_by(id=component_id, is_active=True).first()
    if not component:
        return jsonify({'error': 'Component not found or inactive.'}), 404

    def numeric_value(key, *, required=False, minimum=0, maximum=None, integer=False):
        value = data.get(key)
        if value in (None, ''):
            if required:
                raise ValueError(f'{key} is required.')
            return None
        if isinstance(value, bool):
            raise ValueError(f'{key} must be a number.')
        try:
            number = float(value)
        except (TypeError, ValueError):
            raise ValueError(f'{key} must be a number.')
        if not math.isfinite(number) or (integer and not number.is_integer()):
            raise ValueError(f'{key} must be a valid {"whole number" if integer else "number"}.')
        if number < minimum or (maximum is not None and number > maximum):
            limit = f'between {minimum} and {maximum}' if maximum is not None else f'at least {minimum}'
            raise ValueError(f'{key} must be {limit}.')
        return int(number) if integer else number

    try:
        odometer = numeric_value('odometer', required=True, integer=True)
        last_service_km = numeric_value('last_service_km', integer=True)
        previous_failures = numeric_value('previous_failures', maximum=100, integer=True)
        average_daily_km = numeric_value('average_daily_km', maximum=5000)
        last_service_date = None
        raw_service_date = data.get('last_service_date')
        if raw_service_date:
            try:
                last_service_date = date.fromisoformat(raw_service_date)
            except (TypeError, ValueError):
                raise ValueError('last_service_date must be a valid YYYY-MM-DD date.')
            if last_service_date > date.today():
                raise ValueError('last_service_date cannot be in the future.')
        if last_service_km is not None and last_service_km > odometer:
            raise ValueError('last_service_km cannot exceed odometer.')
    except ValueError as error:
        return jsonify({'error': str(error)}), 400

    artifact = load_model_artifact()
    if artifact is None:
        return jsonify({'error': 'Train the failure model before running an assessment.'}), 409

    input_data = {
        'odometer': odometer,
        'last_service_km': last_service_km,
        'last_service_date': last_service_date,
        'previous_failures': previous_failures,
        'average_daily_km': average_daily_km,
    }
    result = compute_risk_score(vehicle, component, input_data=input_data, artifact=artifact)
    FailurePrediction.query.filter_by(
        vehicle_id=vehicle.id,
        component_id=component.id,
        is_current=True,
    ).update({'is_current': False})
    prediction = FailurePrediction(
        vehicle_id=vehicle.id,
        component_id=component.id,
        risk_category=result['risk_category'],
        risk_score=result['score'],
        contributing_factors=json.dumps(result['factors']),
        last_service_date=last_service_date,
        last_service_km=last_service_km,
        km_since_last_service=result['km_since_last'],
        days_since_last_service=result['days_since_last'],
        recommended_action=result['recommended_action'],
        suggested_service_window=result['suggested_window'],
        data_sufficient=result['data_sufficient'],
        assessment_method='DATABASE_TRAINED_RF_V3',
        model_version=result['model_version'],
        is_current=True,
    )
    db.session.add(prediction)
    log_action(
        'PREDICT',
        'VEHICLE_COMPONENT',
        component.id,
        f'Model assessment for {vehicle.registration_number}: {component.name}',
    )
    db.session.commit()

    return jsonify({
        'prediction_id': prediction.id,
        'vehicle_id': vehicle.id,
        'vehicle_reg': vehicle.registration_number,
        'vehicle_name': f'{vehicle.make} {vehicle.model}',
        'component_id': component.id,
        'component_name': component.name,
        'risk_score': result['score'],
        'repair_needed_probability': result['probability'],
        'risk_category': result['risk_category'],
        'contributing_factors': result['factors'],
        'features_used': result['features_used'],
        'recommended_action': result['recommended_action'],
        'suggested_service_window': result['suggested_window'],
        'data_sufficient': result['data_sufficient'],
        'assessment_method': 'DATABASE_TRAINED_RF_V3',
        'model_version': result['model_version'],
        'score_note': result['score_note'],
        'model_data_note': artifact['metadata']['training_data_note'],
    }), 200
