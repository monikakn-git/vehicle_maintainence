"""Vehicles CRUD routes."""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from sqlalchemy import func, or_, and_
from app.extensions import db
from app.models import Vehicle, Owner, ServiceCenter
from app.auth import can_access_vehicle, get_current_user, require_roles, log_action

vehicles_bp = Blueprint('vehicles', __name__)


def paginate(query, page, per_page):
    page = max(1, int(page))
    per_page = min(100, max(1, int(per_page)))
    paginated = query.paginate(page=page, per_page=per_page, error_out=False)
    return paginated


@vehicles_bp.route('', methods=['GET'])
@jwt_required()
def list_vehicles():
    vehicle_categories = {
        'bikes': ['MOTORCYCLE'],
        'cars': ['SEDAN', 'SUV', 'HATCHBACK', 'COUPE'],
        'other': ['TRUCK', 'BUS', 'VAN', 'PICKUP', 'OTHER'],
    }
    user = get_current_user()
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    search = request.args.get('search', '').strip()
    status = request.args.get('status', '')
    vehicle_type = request.args.get('type', '')
    category = request.args.get('category', '').lower()
    fuel_type = request.args.get('fuel', '')
    owner_id = request.args.get('owner_id', type=int)
    sort_by = request.args.get('sort', 'registration_number')
    sort_dir = request.args.get('dir', 'asc')

    if category and category not in vehicle_categories:
        return jsonify({'error': 'Category must be bikes, cars, or other'}), 400

    query = Vehicle.query

    # Role-based filter
    if user.role == 'VEHICLE_OWNER':
        from app.models import Owner as OwnerModel
        owner = OwnerModel.query.filter_by(user_id=user.id).first()
        if owner:
            query = query.filter_by(owner_id=owner.id)
        else:
            return jsonify({
                'items': [],
                'vehicles': [],
                'total': 0,
                'pages': 0,
                'page': page,
                'category_counts': {'all': 0, 'bikes': 0, 'cars': 0, 'other': 0},
            }), 200

    if search:
        query = query.filter(or_(
            Vehicle.vehicle_code.ilike(f'%{search}%'),
            Vehicle.registration_number.ilike(f'%{search}%'),
            Vehicle.make.ilike(f'%{search}%'),
            Vehicle.model.ilike(f'%{search}%'),
            Vehicle.vin.ilike(f'%{search}%'),
        ))
    if status:
        query = query.filter_by(status=status)
    if vehicle_type:
        query = query.filter_by(vehicle_type=vehicle_type)
    if fuel_type:
        query = query.filter_by(fuel_type=fuel_type)
    if owner_id:
        query = query.filter_by(owner_id=owner_id)

    type_counts = dict(
        query.with_entities(Vehicle.vehicle_type, func.count(Vehicle.id))
        .group_by(Vehicle.vehicle_type)
        .all()
    )
    category_counts = {
        'bikes': type_counts.get('MOTORCYCLE', 0),
        'cars': sum(type_counts.get(vehicle_type, 0)
                    for vehicle_type in vehicle_categories['cars']),
        'other': sum(type_counts.get(vehicle_type, 0)
                     for vehicle_type in vehicle_categories['other']),
    }
    category_counts['all'] = sum(category_counts.values())

    if category:
        query = query.filter(Vehicle.vehicle_type.in_(vehicle_categories[category]))

    # Sorting
    sort_col = getattr(Vehicle, sort_by, Vehicle.registration_number)
    if sort_dir == 'desc':
        query = query.order_by(sort_col.desc())
    else:
        query = query.order_by(sort_col.asc())

    paged = paginate(query, page, per_page)

    return jsonify({
        'items': [v.to_dict(include_stats=True) for v in paged.items],
        'vehicles': [v.to_dict(include_stats=True) for v in paged.items],
        'total': paged.total,
        'pages': paged.pages,
        'page': paged.page,
        'per_page': paged.per_page,
        'category_counts': category_counts,
    }), 200


@vehicles_bp.route('/<int:vehicle_id>', methods=['GET'])
@jwt_required()
def get_vehicle(vehicle_id):
    vehicle = Vehicle.query.get_or_404(vehicle_id)
    user = get_current_user()

    if not can_access_vehicle(user, vehicle):
        return jsonify({'error': 'Access denied'}), 403

    data = vehicle.to_dict(include_stats=True)
    data['owner'] = vehicle.owner.to_dict() if vehicle.owner else None
    data['service_center'] = vehicle.service_center.to_dict() if vehicle.service_center else None
    return jsonify(data), 200


@vehicles_bp.route('', methods=['POST'])
@jwt_required()
@require_roles('ADMIN', 'FLEET_MANAGER', 'SERVICE_MANAGER')
def create_vehicle():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'No data provided'}), 400

    required = ['registration_number', 'make', 'model', 'year', 'vehicle_type', 'fuel_type']
    for field in required:
        if not data.get(field):
            return jsonify({'error': f'{field} is required'}), 400

    if Vehicle.query.filter_by(registration_number=data['registration_number']).first():
        return jsonify({'error': 'Registration number already exists'}), 409

    raw_vehicle_code = data.get('vehicle_code')
    if raw_vehicle_code is not None and not isinstance(raw_vehicle_code, str):
        return jsonify({'error': 'vehicle_code must be text'}), 400
    vehicle_code = raw_vehicle_code.strip().upper() if raw_vehicle_code else None
    if vehicle_code and Vehicle.query.filter_by(vehicle_code=vehicle_code).first():
        return jsonify({'error': 'Vehicle code already exists'}), 409

    if data.get('vin') and Vehicle.query.filter_by(vin=data['vin']).first():
        return jsonify({'error': 'VIN already exists'}), 409

    from datetime import date as date_type
    import datetime as dt

    reg_date = None
    if data.get('registration_date'):
        try:
            reg_date = dt.date.fromisoformat(data['registration_date'])
        except ValueError:
            return jsonify({'error': 'Invalid registration_date format (YYYY-MM-DD)'}), 400

    vehicle = Vehicle(
        vehicle_code=vehicle_code,
        registration_number=data['registration_number'].strip().upper(),
        vin=data.get('vin', '').strip().upper() or None,
        make=data['make'].strip(),
        model=data['model'].strip(),
        year=int(data['year']),
        vehicle_type=data['vehicle_type'],
        fuel_type=data['fuel_type'],
        color=data.get('color', '').strip() or None,
        transmission=data.get('transmission', 'MANUAL'),
        owner_id=data.get('owner_id'),
        service_center_id=data.get('service_center_id'),
        registration_date=reg_date,
        current_odometer=int(data.get('current_odometer', 0)),
        status=data.get('status', 'ACTIVE'),
        notes=data.get('notes', ''),
    )
    db.session.add(vehicle)
    db.session.flush()
    log_action('CREATE', 'VEHICLE', vehicle.id, f'Created vehicle {vehicle.registration_number}')
    db.session.commit()
    return jsonify(vehicle.to_dict()), 201


@vehicles_bp.route('/<int:vehicle_id>', methods=['PUT'])
@jwt_required()
@require_roles('ADMIN', 'FLEET_MANAGER', 'SERVICE_MANAGER')
def update_vehicle(vehicle_id):
    vehicle = Vehicle.query.get_or_404(vehicle_id)
    data = request.get_json()
    if not data:
        return jsonify({'error': 'No data provided'}), 400

    old_vals = vehicle.to_dict()

    if 'vehicle_code' in data:
        raw_vehicle_code = data['vehicle_code']
        if raw_vehicle_code is not None and not isinstance(raw_vehicle_code, str):
            return jsonify({'error': 'vehicle_code must be text'}), 400
        vehicle_code = raw_vehicle_code.strip().upper() if raw_vehicle_code else None
        existing = Vehicle.query.filter(
            Vehicle.vehicle_code == vehicle_code,
            Vehicle.id != vehicle_id,
        ).first() if vehicle_code else None
        if existing:
            return jsonify({'error': 'Vehicle code already exists'}), 409
        vehicle.vehicle_code = vehicle_code

    if 'registration_number' in data:
        reg = data['registration_number'].strip().upper()
        existing = Vehicle.query.filter(
            Vehicle.registration_number == reg,
            Vehicle.id != vehicle_id
        ).first()
        if existing:
            return jsonify({'error': 'Registration number already exists'}), 409
        vehicle.registration_number = reg

    for field in ['make', 'model', 'color', 'notes', 'status', 'vehicle_type', 'fuel_type', 'transmission']:
        if field in data:
            setattr(vehicle, field, data[field])

    if 'year' in data:
        vehicle.year = int(data['year'])
    if 'current_odometer' in data:
        new_odo = int(data['current_odometer'])
        if new_odo < vehicle.current_odometer:
            return jsonify({'error': 'Odometer reading cannot decrease'}), 400
        vehicle.current_odometer = new_odo
    if 'owner_id' in data:
        vehicle.owner_id = data['owner_id']
    if 'service_center_id' in data:
        vehicle.service_center_id = data['service_center_id']

    try:
        log_action('UPDATE', 'VEHICLE', vehicle.id, f'Updated vehicle {vehicle.registration_number}',
                   old_values=old_vals)
        db.session.commit()
        return jsonify(vehicle.to_dict()), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@vehicles_bp.route('/<int:vehicle_id>', methods=['DELETE'])
@jwt_required()
@require_roles('ADMIN', 'FLEET_MANAGER')
def delete_vehicle(vehicle_id):
    vehicle = Vehicle.query.get_or_404(vehicle_id)

    # Check for active service records
    active_services = vehicle.service_records.filter(
        Vehicle.query.join('service_records').filter_by(vehicle_id=vehicle_id)
    )
    # Safe check — just count service records
    if vehicle.service_records.count() > 0:
        # Archive instead of delete
        vehicle.status = 'ARCHIVED'
        log_action('ARCHIVE', 'VEHICLE', vehicle_id,
                   f'Archived vehicle {vehicle.registration_number} (has service history)')
        db.session.commit()
        return jsonify({'message': 'Vehicle archived (has service records)', 'archived': True}), 200

    log_action('DELETE', 'VEHICLE', vehicle_id, f'Deleted vehicle {vehicle.registration_number}')
    db.session.delete(vehicle)
    db.session.commit()
    return jsonify({'message': 'Vehicle deleted'}), 200


@vehicles_bp.route('/<int:vehicle_id>/history', methods=['GET'])
@jwt_required()
def vehicle_history(vehicle_id):
    vehicle = Vehicle.query.get_or_404(vehicle_id)
    if not can_access_vehicle(get_current_user(), vehicle):
        return jsonify({'error': 'Access denied'}), 403
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)

    from app.models import ServiceRecord
    paged = ServiceRecord.query.filter_by(vehicle_id=vehicle_id).order_by(
        ServiceRecord.start_date.desc()
    ).paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        'items': [r.to_dict() for r in paged.items],
        'total': paged.total,
        'pages': paged.pages,
        'page': paged.page,
    }), 200


@vehicles_bp.route('/<int:vehicle_id>/components', methods=['GET'])
@jwt_required()
def vehicle_components(vehicle_id):
    vehicle = Vehicle.query.get_or_404(vehicle_id)
    if not can_access_vehicle(get_current_user(), vehicle):
        return jsonify({'error': 'Access denied'}), 403
    from app.models import PartReplacement
    # Get latest replacement per component
    replacements = PartReplacement.query.filter_by(vehicle_id=vehicle_id).order_by(
        PartReplacement.replacement_date.desc()
    ).all()
    return jsonify([r.to_dict() for r in replacements]), 200
