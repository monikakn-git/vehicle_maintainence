"""Service records routes."""
import datetime
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from sqlalchemy import or_
from app.extensions import db
from app.models import ServiceRecord, Vehicle, Mechanic, ServiceCenter, PartInventory, StockMovement
from app.auth import can_access_vehicle, require_roles, get_current_user, log_action

service_records_bp = Blueprint('service_records', __name__)


@service_records_bp.route('', methods=['GET'])
@jwt_required()
def list_records():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    search = request.args.get('search', '').strip()
    status = request.args.get('status', '')
    service_type = request.args.get('type', '')
    vehicle_id = request.args.get('vehicle_id', type=int)
    mechanic_id = request.args.get('mechanic_id', type=int)
    center_id = request.args.get('center_id', type=int)
    user = get_current_user()

    query = ServiceRecord.query.join(Vehicle)

    if user.role == 'VEHICLE_OWNER':
        from app.models import Owner
        owner = Owner.query.filter_by(user_id=user.id).first()
        if owner:
            query = query.filter(Vehicle.owner_id == owner.id)
        else:
            return jsonify({'items': [], 'total': 0, 'pages': 0, 'page': 1}), 200
    elif user.role == 'MECHANIC':
        from app.models import Mechanic as MechanicModel
        mech = MechanicModel.query.filter_by(name=user.full_name).first()
        if mech:
            query = query.filter(ServiceRecord.mechanic_id == mech.id)

    if search:
        query = query.filter(or_(
            Vehicle.registration_number.ilike(f'%{search}%'),
            ServiceRecord.service_code.ilike(f'%{search}%'),
            ServiceRecord.reported_problem.ilike(f'%{search}%'),
            ServiceRecord.invoice_number.ilike(f'%{search}%'),
        ))
    if status:
        query = query.filter(ServiceRecord.status == status)
    if service_type:
        query = query.filter(ServiceRecord.service_type == service_type)
    if vehicle_id:
        query = query.filter(ServiceRecord.vehicle_id == vehicle_id)
    if mechanic_id:
        query = query.filter(ServiceRecord.mechanic_id == mechanic_id)
    if center_id:
        query = query.filter(ServiceRecord.service_center_id == center_id)

    paged = query.order_by(ServiceRecord.start_date.desc()).paginate(
        page=page, per_page=per_page, error_out=False)

    return jsonify({
        'items': [r.to_dict() for r in paged.items],
        'total': paged.total,
        'pages': paged.pages,
        'page': paged.page,
    }), 200


@service_records_bp.route('/<int:record_id>', methods=['GET'])
@jwt_required()
def get_record(record_id):
    record = ServiceRecord.query.get_or_404(record_id)
    if not can_access_vehicle(get_current_user(), record.vehicle):
        return jsonify({'error': 'Access denied'}), 403
    data = record.to_dict()
    data['part_replacements'] = [r.to_dict() for r in record.part_replacements.all()]
    data['inspection_outcomes'] = [o.to_dict() for o in record.inspection_outcomes.all()]
    return jsonify(data), 200


@service_records_bp.route('', methods=['POST'])
@jwt_required()
@require_roles('ADMIN', 'FLEET_MANAGER', 'SERVICE_MANAGER', 'MECHANIC')
def create_record():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'No data provided'}), 400

    required = ['vehicle_id', 'service_type', 'start_date', 'odometer_reading']
    for f in required:
        if not data.get(f) and data.get(f) != 0:
            return jsonify({'error': f'{f} is required'}), 400

    vehicle = Vehicle.query.get(data['vehicle_id'])
    if not vehicle:
        return jsonify({'error': 'Vehicle not found'}), 404

    try:
        start_date = datetime.datetime.fromisoformat(data['start_date'])
    except ValueError:
        return jsonify({'error': 'Invalid start_date format'}), 400

    raw_service_code = data.get('service_code')
    if raw_service_code is not None and not isinstance(raw_service_code, str):
        return jsonify({'error': 'service_code must be text'}), 400
    service_code = raw_service_code.strip().upper() if raw_service_code else None
    if service_code and ServiceRecord.query.filter_by(service_code=service_code).first():
        return jsonify({'error': 'Service code already exists'}), 409

    labor_cost = float(data.get('labor_cost', 0))
    parts_cost = float(data.get('parts_cost', 0))
    other_charges = float(data.get('other_charges', 0))

    record = ServiceRecord(
        service_code=service_code,
        vehicle_id=data['vehicle_id'],
        service_center_id=data.get('service_center_id'),
        mechanic_id=data.get('mechanic_id'),
        service_type=data['service_type'],
        reported_problem=data.get('reported_problem', ''),
        inspection_findings=data.get('inspection_findings', ''),
        work_performed=data.get('work_performed', ''),
        start_date=start_date,
        odometer_reading=int(data['odometer_reading']),
        labor_cost=labor_cost,
        parts_cost=parts_cost,
        other_charges=other_charges,
        total_cost=labor_cost + parts_cost + other_charges,
        status=data.get('status', 'SCHEDULED'),
        notes=data.get('notes', ''),
        invoice_number=data.get('invoice_number', ''),
    )

    # Update vehicle status if in service
    if record.status in ('IN_PROGRESS', 'WAITING_PARTS'):
        vehicle.status = 'IN_SERVICE'

    db.session.add(record)
    db.session.flush()
    log_action('CREATE', 'SERVICE_RECORD', record.id,
               f'Created service record for {vehicle.registration_number}')
    db.session.commit()
    return jsonify(record.to_dict()), 201


@service_records_bp.route('/<int:record_id>', methods=['PUT'])
@jwt_required()
@require_roles('ADMIN', 'FLEET_MANAGER', 'SERVICE_MANAGER', 'MECHANIC')
def update_record(record_id):
    record = ServiceRecord.query.get_or_404(record_id)
    data = request.get_json()
    if not data:
        return jsonify({'error': 'No data provided'}), 400

    old_status = record.status

    if 'service_code' in data:
        raw_service_code = data['service_code']
        if raw_service_code is not None and not isinstance(raw_service_code, str):
            return jsonify({'error': 'service_code must be text'}), 400
        service_code = raw_service_code.strip().upper() if raw_service_code else None
        existing = ServiceRecord.query.filter(
            ServiceRecord.service_code == service_code,
            ServiceRecord.id != record_id,
        ).first() if service_code else None
        if existing:
            return jsonify({'error': 'Service code already exists'}), 409
        record.service_code = service_code

    for field in ['service_type', 'reported_problem', 'inspection_findings',
                  'work_performed', 'status', 'notes', 'invoice_number',
                  'service_center_id', 'mechanic_id']:
        if field in data:
            setattr(record, field, data[field])

    if 'labor_cost' in data or 'parts_cost' in data or 'other_charges' in data:
        record.labor_cost = float(data.get('labor_cost', record.labor_cost or 0))
        record.parts_cost = float(data.get('parts_cost', record.parts_cost or 0))
        record.other_charges = float(data.get('other_charges', record.other_charges or 0))
        record.calculate_total()

    if 'completion_date' in data and data['completion_date']:
        try:
            record.completion_date = datetime.datetime.fromisoformat(data['completion_date'])
        except ValueError:
            return jsonify({'error': 'Invalid completion_date format'}), 400

    if 'next_service_date' in data and data['next_service_date']:
        try:
            record.next_service_date = datetime.date.fromisoformat(data['next_service_date'])
        except ValueError:
            pass

    if 'next_service_km' in data:
        record.next_service_km = data['next_service_km']

    # If completing, restore vehicle to ACTIVE
    if data.get('status') == 'COMPLETED' and old_status != 'COMPLETED':
        vehicle = record.vehicle
        if vehicle:
            vehicle.status = 'ACTIVE'
            if data.get('odometer_update') and record.odometer_reading > vehicle.current_odometer:
                vehicle.current_odometer = record.odometer_reading

    log_action('UPDATE', 'SERVICE_RECORD', record_id,
               f'Updated service record status to {record.status}')
    db.session.commit()
    return jsonify(record.to_dict()), 200


@service_records_bp.route('/<int:record_id>/complete', methods=['POST'])
@jwt_required()
@require_roles('ADMIN', 'FLEET_MANAGER', 'SERVICE_MANAGER', 'MECHANIC')
def complete_record(record_id):
    """Mark a service record as completed with full details."""
    record = ServiceRecord.query.get_or_404(record_id)
    if record.status == 'COMPLETED':
        return jsonify({'error': 'Record is already completed'}), 400

    data = request.get_json() or {}

    record.status = 'COMPLETED'
    record.completion_date = datetime.datetime.now()
    record.work_performed = data.get('work_performed', record.work_performed)
    record.inspection_findings = data.get('inspection_findings', record.inspection_findings)
    record.notes = data.get('notes', record.notes)

    if data.get('labor_cost') is not None:
        record.labor_cost = float(data['labor_cost'])
    if data.get('parts_cost') is not None:
        record.parts_cost = float(data['parts_cost'])
    if data.get('other_charges') is not None:
        record.other_charges = float(data['other_charges'])
    record.calculate_total()

    if data.get('next_service_date'):
        try:
            record.next_service_date = datetime.date.fromisoformat(data['next_service_date'])
        except ValueError:
            pass
    if data.get('next_service_km'):
        record.next_service_km = int(data['next_service_km'])

    # Restore vehicle status
    vehicle = record.vehicle
    if vehicle:
        vehicle.status = 'ACTIVE'
        if record.odometer_reading > vehicle.current_odometer:
            vehicle.current_odometer = record.odometer_reading

    log_action('COMPLETE', 'SERVICE_RECORD', record_id,
               f'Completed service for {vehicle.registration_number if vehicle else record_id}')
    db.session.commit()
    return jsonify(record.to_dict()), 200
