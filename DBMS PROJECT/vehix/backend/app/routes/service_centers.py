"""Service Centers routes."""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from sqlalchemy import or_
from app.extensions import db
from app.models import ServiceCenter, Mechanic, ServiceRecord
from app.auth import require_roles, log_action

service_centers_bp = Blueprint('service_centers', __name__)


@service_centers_bp.route('', methods=['GET'])
@jwt_required()
def list_service_centers():
    """List service centers with search, filter, and pagination."""
    page = request.args.get('page', 1, type=int)
    per_page = min(request.args.get('per_page', 20, type=int), 100)
    search = request.args.get('search', '').strip()
    city = request.args.get('city')
    state = request.args.get('state')
    is_active = request.args.get('is_active')

    query = ServiceCenter.query

    if search:
        search_filter = or_(
            ServiceCenter.name.ilike(f'%{search}%'),
            ServiceCenter.code.ilike(f'%{search}%'),
            ServiceCenter.city.ilike(f'%{search}%'),
            ServiceCenter.manager_name.ilike(f'%{search}%'),
        )
        query = query.filter(search_filter)

    if city:
        query = query.filter(ServiceCenter.city.ilike(f'%{city}%'))
    if state:
        query = query.filter(ServiceCenter.state.ilike(f'%{state}%'))
    if is_active is not None:
        query = query.filter(ServiceCenter.is_active == (is_active.lower() == 'true'))

    query = query.order_by(ServiceCenter.name.asc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        'service_centers': [sc.to_dict(include_stats=True) for sc in pagination.items],
        'total': pagination.total,
        'page': pagination.page,
        'pages': pagination.pages,
        'per_page': per_page,
    })


@service_centers_bp.route('/<int:sc_id>', methods=['GET'])
@jwt_required()
def get_service_center(sc_id):
    """Get service center details by ID."""
    sc = ServiceCenter.query.get_or_404(sc_id)
    data = sc.to_dict(include_stats=True)
    # Include mechanics
    data['mechanics'] = [m.to_dict() for m in sc.mechanics.filter_by(is_active=True).all()]
    return jsonify(data)


@service_centers_bp.route('', methods=['POST'])
@jwt_required()
@require_roles('ADMIN', 'SERVICE_MANAGER')
def create_service_center():
    """Create a new service center."""
    data = request.get_json() or {}
    required_fields = ['name', 'code']
    for f in required_fields:
        if not data.get(f):
            return jsonify({'error': f'{f} is required'}), 400

    if ServiceCenter.query.filter_by(code=data['code'].upper()).first():
        return jsonify({'error': f"Service center code '{data['code']}' already exists"}), 409

    sc = ServiceCenter(
        name=data['name'].strip(),
        code=data['code'].strip().upper(),
        address=data.get('address'),
        city=data.get('city'),
        state=data.get('state'),
        phone=data.get('phone'),
        email=data.get('email'),
        capacity=data.get('capacity', 10),
        operating_hours=data.get('operating_hours', '09:00 - 18:00'),
        manager_name=data.get('manager_name'),
        is_active=data.get('is_active', True),
        specializations=data.get('specializations'),
    )
    db.session.add(sc)
    db.session.commit()
    log_action('CREATE_SERVICE_CENTER', 'ServiceCenter', sc.id, f"Created service center {sc.name}")
    return jsonify(sc.to_dict(include_stats=True)), 201


@service_centers_bp.route('/<int:sc_id>', methods=['PUT', 'PATCH'])
@jwt_required()
@require_roles('ADMIN', 'SERVICE_MANAGER')
def update_service_center(sc_id):
    """Update a service center."""
    sc = ServiceCenter.query.get_or_404(sc_id)
    data = request.get_json() or {}

    fields = ['name', 'address', 'city', 'state', 'phone', 'email',
              'capacity', 'operating_hours', 'manager_name', 'is_active', 'specializations']
    for f in fields:
        if f in data:
            setattr(sc, f, data[f])

    if 'code' in data and data['code'].strip().upper() != sc.code:
        existing = ServiceCenter.query.filter_by(code=data['code'].strip().upper()).first()
        if existing:
            return jsonify({'error': 'Code already in use'}), 409
        sc.code = data['code'].strip().upper()

    db.session.commit()
    log_action('UPDATE_SERVICE_CENTER', 'ServiceCenter', sc.id, f"Updated service center {sc.name}")
    return jsonify(sc.to_dict(include_stats=True))


@service_centers_bp.route('/<int:sc_id>', methods=['DELETE'])
@jwt_required()
@require_roles('ADMIN')
def delete_service_center(sc_id):
    """Soft delete or deactivate a service center."""
    sc = ServiceCenter.query.get_or_404(sc_id)
    sc.is_active = False
    db.session.commit()
    log_action('DEACTIVATE_SERVICE_CENTER', 'ServiceCenter', sc.id, f"Deactivated service center {sc.name}")
    return jsonify({'message': f"Service center '{sc.name}' deactivated successfully"})
