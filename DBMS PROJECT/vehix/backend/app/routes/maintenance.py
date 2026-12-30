"""Maintenance schedules routes."""
import datetime
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from app.extensions import db
from app.models import MaintenanceSchedule, Vehicle, Component, Mechanic, ServiceCenter
from app.auth import require_roles, get_current_user, log_action

maintenance_bp = Blueprint('maintenance', __name__)


@maintenance_bp.route('', methods=['GET'])
@jwt_required()
def list_schedules():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    status = request.args.get('status', '')
    priority = request.args.get('priority', '')
    vehicle_id = request.args.get('vehicle_id', type=int)
    from_date = request.args.get('from_date', '')
    to_date = request.args.get('to_date', '')
    user = get_current_user()

    query = MaintenanceSchedule.query

    if user.role == 'VEHICLE_OWNER':
        from app.models import Owner
        owner = Owner.query.filter_by(user_id=user.id).first()
        if owner:
            query = query.join(Vehicle).filter(Vehicle.owner_id == owner.id)

    if status:
        query = query.filter(MaintenanceSchedule.status == status)
    if priority:
        query = query.filter(MaintenanceSchedule.priority == priority)
    if vehicle_id:
        query = query.filter(MaintenanceSchedule.vehicle_id == vehicle_id)
    if from_date:
        try:
            query = query.filter(MaintenanceSchedule.due_date >= datetime.date.fromisoformat(from_date))
        except ValueError:
            pass
    if to_date:
        try:
            query = query.filter(MaintenanceSchedule.due_date <= datetime.date.fromisoformat(to_date))
        except ValueError:
            pass

    paged = query.order_by(
        MaintenanceSchedule.due_date.asc().nullsfirst(),
        MaintenanceSchedule.priority.desc()
    ).paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        'items': [s.to_dict() for s in paged.items],
        'total': paged.total,
        'pages': paged.pages,
        'page': paged.page,
    }), 200


@maintenance_bp.route('/overdue', methods=['GET'])
@jwt_required()
def overdue():
    today = datetime.date.today()
    overdue_items = MaintenanceSchedule.query.filter(
        MaintenanceSchedule.status.in_(['PENDING', 'SCHEDULED']),
        MaintenanceSchedule.due_date < today
    ).order_by(MaintenanceSchedule.due_date.asc()).limit(50).all()
    return jsonify([s.to_dict() for s in overdue_items]), 200


@maintenance_bp.route('/<int:schedule_id>', methods=['GET'])
@jwt_required()
def get_schedule(schedule_id):
    schedule = MaintenanceSchedule.query.get_or_404(schedule_id)
    return jsonify(schedule.to_dict()), 200


@maintenance_bp.route('', methods=['POST'])
@jwt_required()
@require_roles('ADMIN', 'FLEET_MANAGER', 'SERVICE_MANAGER')
def create_schedule():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'No data provided'}), 400

    if not data.get('vehicle_id') or not data.get('task_name'):
        return jsonify({'error': 'vehicle_id and task_name are required'}), 400

    due_date = None
    if data.get('due_date'):
        try:
            due_date = datetime.date.fromisoformat(data['due_date'])
        except ValueError:
            return jsonify({'error': 'Invalid due_date format'}), 400

    schedule = MaintenanceSchedule(
        vehicle_id=data['vehicle_id'],
        component_id=data.get('component_id'),
        service_center_id=data.get('service_center_id'),
        mechanic_id=data.get('mechanic_id'),
        task_name=data['task_name'].strip(),
        description=data.get('description', ''),
        due_date=due_date,
        due_km=data.get('due_km'),
        estimated_duration_hours=data.get('estimated_duration_hours'),
        priority=data.get('priority', 'MEDIUM'),
        status=data.get('status', 'PENDING'),
        recurrence_interval_days=data.get('recurrence_interval_days'),
        recurrence_interval_km=data.get('recurrence_interval_km'),
        is_personalized=data.get('is_personalized', False),
    )
    db.session.add(schedule)
    db.session.flush()
    log_action('CREATE', 'MAINTENANCE_SCHEDULE', schedule.id,
               f'Scheduled: {schedule.task_name}')
    db.session.commit()
    return jsonify(schedule.to_dict()), 201


@maintenance_bp.route('/<int:schedule_id>', methods=['PUT'])
@jwt_required()
@require_roles('ADMIN', 'FLEET_MANAGER', 'SERVICE_MANAGER')
def update_schedule(schedule_id):
    schedule = MaintenanceSchedule.query.get_or_404(schedule_id)
    data = request.get_json()
    if not data:
        return jsonify({'error': 'No data provided'}), 400

    for field in ['task_name', 'description', 'priority', 'status',
                  'mechanic_id', 'service_center_id', 'component_id',
                  'due_km', 'estimated_duration_hours', 'completion_notes',
                  'recurrence_interval_days', 'recurrence_interval_km']:
        if field in data:
            setattr(schedule, field, data[field])

    if 'due_date' in data and data['due_date']:
        try:
            schedule.due_date = datetime.date.fromisoformat(data['due_date'])
        except ValueError:
            return jsonify({'error': 'Invalid due_date'}), 400

    if 'completion_date' in data and data['completion_date']:
        try:
            schedule.completion_date = datetime.date.fromisoformat(data['completion_date'])
        except ValueError:
            pass

    log_action('UPDATE', 'MAINTENANCE_SCHEDULE', schedule_id, f'Updated schedule: {schedule.task_name}')
    db.session.commit()
    return jsonify(schedule.to_dict()), 200


@maintenance_bp.route('/<int:schedule_id>/complete', methods=['POST'])
@jwt_required()
@require_roles('ADMIN', 'FLEET_MANAGER', 'SERVICE_MANAGER', 'MECHANIC')
def complete_schedule(schedule_id):
    schedule = MaintenanceSchedule.query.get_or_404(schedule_id)
    data = request.get_json() or {}

    schedule.status = 'COMPLETED'
    schedule.completion_date = datetime.date.today()
    schedule.completion_notes = data.get('completion_notes', '')

    # Create next recurrence if configured
    if schedule.recurrence_interval_days:
        next_due = datetime.date.today() + datetime.timedelta(days=schedule.recurrence_interval_days)
        next_schedule = MaintenanceSchedule(
            vehicle_id=schedule.vehicle_id,
            component_id=schedule.component_id,
            service_center_id=schedule.service_center_id,
            mechanic_id=schedule.mechanic_id,
            task_name=schedule.task_name,
            description=schedule.description,
            due_date=next_due,
            estimated_duration_hours=schedule.estimated_duration_hours,
            priority=schedule.priority,
            status='PENDING',
            recurrence_interval_days=schedule.recurrence_interval_days,
            recurrence_interval_km=schedule.recurrence_interval_km,
            is_personalized=schedule.is_personalized,
        )
        db.session.add(next_schedule)

    log_action('COMPLETE', 'MAINTENANCE_SCHEDULE', schedule_id, f'Completed: {schedule.task_name}')
    db.session.commit()
    return jsonify(schedule.to_dict()), 200


@maintenance_bp.route('/<int:schedule_id>', methods=['DELETE'])
@jwt_required()
@require_roles('ADMIN', 'FLEET_MANAGER', 'SERVICE_MANAGER')
def delete_schedule(schedule_id):
    schedule = MaintenanceSchedule.query.get_or_404(schedule_id)
    schedule.status = 'CANCELLED'
    log_action('CANCEL', 'MAINTENANCE_SCHEDULE', schedule_id, f'Cancelled: {schedule.task_name}')
    db.session.commit()
    return jsonify({'message': 'Schedule cancelled'}), 200
