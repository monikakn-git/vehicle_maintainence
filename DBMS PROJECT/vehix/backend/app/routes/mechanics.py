"""Mechanics routes."""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from sqlalchemy import or_
from app.extensions import db
from app.models import Mechanic, ServiceCenter, ServiceRecord
from app.auth import require_roles, log_action

mechanics_bp = Blueprint('mechanics', __name__)


@mechanics_bp.route('', methods=['GET'])
@jwt_required()
def list_mechanics():
    """List mechanics with search, filter, and pagination."""
    page = request.args.get('page', 1, type=int)
    per_page = min(request.args.get('per_page', 20, type=int), 100)
    search = request.args.get('search', '').strip()
    service_center_id = request.args.get('service_center_id', type=int)
    status = request.args.get('status')
    shift = request.args.get('shift')
    is_active = request.args.get('is_active')

    query = Mechanic.query

    if search:
        search_filter = or_(
            Mechanic.name.ilike(f'%{search}%'),
            Mechanic.employee_id.ilike(f'%{search}%'),
            Mechanic.specialization.ilike(f'%{search}%'),
            Mechanic.email.ilike(f'%{search}%'),
        )
        query = query.filter(search_filter)

    if service_center_id:
        query = query.filter(Mechanic.service_center_id == service_center_id)
    if status:
        query = query.filter(Mechanic.status == status)
    if shift:
        query = query.filter(Mechanic.shift == shift)
    if is_active is not None:
        query = query.filter(Mechanic.is_active == (is_active.lower() == 'true'))

    query = query.order_by(Mechanic.experience_years.asc(), Mechanic.employee_id.asc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        'mechanics': [m.to_dict() for m in pagination.items],
        'total': pagination.total,
        'page': pagination.page,
        'pages': pagination.pages,
        'per_page': per_page,
    })


@mechanics_bp.route('/<int:mechanic_id>', methods=['GET'])
@jwt_required()
def get_mechanic(mechanic_id):
    """Get mechanic details by ID."""
    mechanic = Mechanic.query.get_or_404(mechanic_id)
    data = mechanic.to_dict()
    # Add active assigned jobs
    active_jobs = ServiceRecord.query.filter(
        ServiceRecord.mechanic_id == mechanic_id,
        ServiceRecord.status.in_(['SCHEDULED', 'IN_PROGRESS', 'WAITING_PARTS'])
    ).all()
    data['active_jobs'] = [j.to_dict() for j in active_jobs]
    data['active_jobs_count'] = len(active_jobs)
    return jsonify(data)


@mechanics_bp.route('', methods=['POST'])
@jwt_required()
@require_roles('ADMIN', 'SERVICE_MANAGER')
def create_mechanic():
    """Create a new mechanic."""
    data = request.get_json() or {}
    required = ['name', 'employee_id']
    for f in required:
        if not data.get(f):
            return jsonify({'error': f'{f} is required'}), 400

    if Mechanic.query.filter_by(employee_id=data['employee_id'].strip().upper()).first():
        return jsonify({'error': f"Employee ID '{data['employee_id']}' already exists"}), 409

    mechanic = Mechanic(
        employee_id=data['employee_id'].strip().upper(),
        name=data['name'].strip(),
        email=data.get('email'),
        phone=data.get('phone'),
        service_center_id=data.get('service_center_id'),
        specialization=data.get('specialization'),
        experience_years=data.get('experience_years', 0),
        status=data.get('status', 'AVAILABLE'),
        shift=data.get('shift', 'MORNING'),
        max_jobs_per_day=data.get('max_jobs_per_day', 4),
        hourly_rate=data.get('hourly_rate'),
        is_active=data.get('is_active', True),
    )
    db.session.add(mechanic)
    db.session.commit()
    log_action('CREATE_MECHANIC', 'Mechanic', mechanic.id, f"Created mechanic {mechanic.name}")
    return jsonify(mechanic.to_dict()), 201


@mechanics_bp.route('/<int:mechanic_id>', methods=['PUT', 'PATCH'])
@jwt_required()
@require_roles('ADMIN', 'SERVICE_MANAGER')
def update_mechanic(mechanic_id):
    """Update a mechanic."""
    mechanic = Mechanic.query.get_or_404(mechanic_id)
    data = request.get_json() or {}

    fields = ['name', 'email', 'phone', 'service_center_id', 'specialization',
              'experience_years', 'status', 'shift', 'max_jobs_per_day', 'hourly_rate', 'is_active']
    for f in fields:
        if f in data:
            setattr(mechanic, f, data[f])

    if 'employee_id' in data and data['employee_id'].strip().upper() != mechanic.employee_id:
        existing = Mechanic.query.filter_by(employee_id=data['employee_id'].strip().upper()).first()
        if existing:
            return jsonify({'error': 'Employee ID already in use'}), 409
        mechanic.employee_id = data['employee_id'].strip().upper()

    db.session.commit()
    log_action('UPDATE_MECHANIC', 'Mechanic', mechanic.id, f"Updated mechanic {mechanic.name}")
    return jsonify(mechanic.to_dict())


@mechanics_bp.route('/<int:mechanic_id>', methods=['DELETE'])
@jwt_required()
@require_roles('ADMIN', 'SERVICE_MANAGER')
def delete_mechanic(mechanic_id):
    """Soft delete or deactivate a mechanic."""
    mechanic = Mechanic.query.get_or_404(mechanic_id)
    mechanic.is_active = False
    mechanic.status = 'INACTIVE'
    db.session.commit()
    log_action('DEACTIVATE_MECHANIC', 'Mechanic', mechanic.id, f"Deactivated mechanic {mechanic.name}")
    return jsonify({'message': f"Mechanic '{mechanic.name}' deactivated successfully"})
