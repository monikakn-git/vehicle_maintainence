"""Alerts routes."""
from datetime import datetime
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.extensions import db
from app.models import Alert, Vehicle
from app.auth import get_current_user, log_action

alerts_bp = Blueprint('alerts', __name__)


@alerts_bp.route('', methods=['GET'])
@jwt_required()
def list_alerts():
    """List system and vehicle alerts."""
    page = request.args.get('page', 1, type=int)
    per_page = min(request.args.get('per_page', 20, type=int), 100)
    is_read = request.args.get('is_read')
    is_resolved = request.args.get('is_resolved')
    severity = request.args.get('severity')
    alert_type = request.args.get('alert_type')
    vehicle_id = request.args.get('vehicle_id', type=int)

    query = Alert.query

    user = get_current_user()
    if user and user.role == 'VEHICLE_OWNER':
        query = query.join(Vehicle).join(Vehicle.owner).filter_by(user_id=user.id)

    if is_read is not None:
        query = query.filter(Alert.is_read == (is_read.lower() == 'true'))
    if is_resolved is not None:
        query = query.filter(Alert.is_resolved == (is_resolved.lower() == 'true'))
    if severity:
        query = query.filter(Alert.severity == severity)
    if alert_type:
        query = query.filter(Alert.alert_type == alert_type)
    if vehicle_id:
        query = query.filter(Alert.vehicle_id == vehicle_id)

    query = query.order_by(Alert.created_at.desc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        'alerts': [a.to_dict() for a in pagination.items],
        'total': pagination.total,
        'page': pagination.page,
        'pages': pagination.pages,
        'per_page': per_page,
    })


@alerts_bp.route('/unread-count', methods=['GET'])
@jwt_required()
def get_unread_count():
    """Get count of unread and critical alerts."""
    user = get_current_user()
    query = Alert.query.filter_by(is_read=False, is_resolved=False)
    if user and user.role == 'VEHICLE_OWNER':
        query = query.join(Vehicle).join(Vehicle.owner).filter_by(user_id=user.id)

    unread_count = query.count()
    critical_count = query.filter(Alert.severity == 'CRITICAL').count()

    return jsonify({
        'unread_count': unread_count,
        'critical_count': critical_count,
    })


@alerts_bp.route('/<int:alert_id>/read', methods=['PATCH', 'POST'])
@jwt_required()
def mark_read(alert_id):
    """Mark a single alert as read."""
    alert = Alert.query.get_or_404(alert_id)
    alert.is_read = True
    db.session.commit()
    return jsonify(alert.to_dict())


@alerts_bp.route('/mark-all-read', methods=['POST'])
@jwt_required()
def mark_all_read():
    """Mark all alerts as read for current context."""
    user = get_current_user()
    query = Alert.query.filter_by(is_read=False)
    if user and user.role == 'VEHICLE_OWNER':
        query = query.join(Vehicle).join(Vehicle.owner).filter_by(user_id=user.id)

    updated_count = query.update({'is_read': True}, synchronize_session=False)
    db.session.commit()
    return jsonify({'message': f'Marked {updated_count} alerts as read'})


@alerts_bp.route('/<int:alert_id>/resolve', methods=['PATCH', 'POST'])
@jwt_required()
def resolve_alert(alert_id):
    """Mark an alert as resolved."""
    alert = Alert.query.get_or_404(alert_id)
    alert.is_resolved = True
    alert.resolved_at = datetime.utcnow()
    alert.resolved_by = get_jwt_identity()
    db.session.commit()
    log_action('RESOLVE_ALERT', 'Alert', alert.id, f"Resolved alert {alert.title}")
    return jsonify(alert.to_dict())


@alerts_bp.route('', methods=['POST'])
@jwt_required()
def create_custom_alert():
    """Create a manual or triggered alert."""
    data = request.get_json() or {}
    if not data.get('title') or not data.get('message'):
        return jsonify({'error': 'title and message are required'}), 400

    alert = Alert(
        vehicle_id=data.get('vehicle_id'),
        alert_type=data.get('alert_type', 'CUSTOM'),
        severity=data.get('severity', 'WARNING'),
        title=data['title'].strip(),
        message=data['message'].strip(),
        related_entity_type=data.get('related_entity_type'),
        related_entity_id=data.get('related_entity_id'),
        action_url=data.get('action_url'),
        dedup_key=data.get('dedup_key'),
    )
    db.session.add(alert)
    db.session.commit()
    return jsonify(alert.to_dict()), 201
