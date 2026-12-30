"""Owners routes."""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from sqlalchemy import or_
from app.extensions import db
from app.models import Owner, Vehicle
from app.auth import require_roles, log_action

owners_bp = Blueprint('owners', __name__)


@owners_bp.route('', methods=['GET'])
@jwt_required()
def list_owners():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    search = request.args.get('search', '').strip()

    query = Owner.query.filter_by(is_active=True)
    if search:
        query = query.filter(or_(
            Owner.owner_code.ilike(f'%{search}%'),
            Owner.name.ilike(f'%{search}%'),
            Owner.email.ilike(f'%{search}%'),
            Owner.phone.ilike(f'%{search}%'),
        ))

    paged = query.order_by(Owner.name).paginate(page=page, per_page=per_page, error_out=False)
    return jsonify({
        'items': [o.to_dict() for o in paged.items],
        'total': paged.total,
        'pages': paged.pages,
        'page': paged.page,
    }), 200


@owners_bp.route('/<int:owner_id>', methods=['GET'])
@jwt_required()
def get_owner(owner_id):
    owner = Owner.query.get_or_404(owner_id)
    data = owner.to_dict()
    data['vehicles'] = [v.to_dict() for v in owner.vehicles.filter_by(status='ACTIVE').all()]
    return jsonify(data), 200


@owners_bp.route('', methods=['POST'])
@jwt_required()
@require_roles('ADMIN', 'FLEET_MANAGER', 'SERVICE_MANAGER')
def create_owner():
    data = request.get_json()
    if not data or not data.get('name'):
        return jsonify({'error': 'Name is required'}), 400

    raw_owner_code = data.get('owner_code')
    if raw_owner_code is not None and not isinstance(raw_owner_code, str):
        return jsonify({'error': 'owner_code must be text'}), 400
    owner_code = raw_owner_code.strip().upper() if raw_owner_code else None
    if owner_code and Owner.query.filter_by(owner_code=owner_code).first():
        return jsonify({'error': 'Owner code already exists'}), 409

    owner = Owner(
        owner_code=owner_code,
        name=data['name'].strip(),
        email=data.get('email', '').strip() or None,
        phone=data.get('phone', '').strip() or None,
        address=data.get('address', ''),
        city=data.get('city', '').strip() or None,
        state=data.get('state', '').strip() or None,
        pincode=data.get('pincode', '').strip() or None,
        owner_type=data.get('owner_type', 'INDIVIDUAL'),
    )
    db.session.add(owner)
    db.session.flush()
    log_action('CREATE', 'OWNER', owner.id, f'Created owner {owner.name}')
    db.session.commit()
    return jsonify(owner.to_dict()), 201


@owners_bp.route('/<int:owner_id>', methods=['PUT'])
@jwt_required()
@require_roles('ADMIN', 'FLEET_MANAGER', 'SERVICE_MANAGER')
def update_owner(owner_id):
    owner = Owner.query.get_or_404(owner_id)
    data = request.get_json()
    if not data:
        return jsonify({'error': 'No data provided'}), 400

    if 'owner_code' in data:
        raw_owner_code = data['owner_code']
        if raw_owner_code is not None and not isinstance(raw_owner_code, str):
            return jsonify({'error': 'owner_code must be text'}), 400
        owner_code = raw_owner_code.strip().upper() if raw_owner_code else None
        existing = Owner.query.filter(
            Owner.owner_code == owner_code,
            Owner.id != owner_id,
        ).first() if owner_code else None
        if existing:
            return jsonify({'error': 'Owner code already exists'}), 409
        owner.owner_code = owner_code

    for field in ['name', 'email', 'phone', 'address', 'city', 'state', 'pincode', 'owner_type']:
        if field in data:
            setattr(owner, field, data[field])

    log_action('UPDATE', 'OWNER', owner_id, f'Updated owner {owner.name}')
    db.session.commit()
    return jsonify(owner.to_dict()), 200


@owners_bp.route('/<int:owner_id>', methods=['DELETE'])
@jwt_required()
@require_roles('ADMIN', 'FLEET_MANAGER')
def delete_owner(owner_id):
    owner = Owner.query.get_or_404(owner_id)
    owner.is_active = False
    log_action('DEACTIVATE', 'OWNER', owner_id, f'Deactivated owner {owner.name}')
    db.session.commit()
    return jsonify({'message': 'Owner deactivated'}), 200
