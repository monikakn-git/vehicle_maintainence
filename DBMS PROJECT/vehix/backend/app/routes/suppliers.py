"""Suppliers routes."""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from sqlalchemy import or_
from app.extensions import db
from app.models import Supplier
from app.auth import require_roles, log_action

suppliers_bp = Blueprint('suppliers', __name__)


@suppliers_bp.route('', methods=['GET'])
@jwt_required()
def list_suppliers():
    """List suppliers with search, filter, and pagination."""
    page = request.args.get('page', 1, type=int)
    per_page = min(request.args.get('per_page', 20, type=int), 100)
    search = request.args.get('search', '').strip()
    city = request.args.get('city')
    is_active = request.args.get('is_active')

    query = Supplier.query

    if search:
        search_filter = or_(
            Supplier.name.ilike(f'%{search}%'),
            Supplier.code.ilike(f'%{search}%'),
            Supplier.contact_person.ilike(f'%{search}%'),
            Supplier.email.ilike(f'%{search}%'),
            Supplier.city.ilike(f'%{search}%'),
        )
        query = query.filter(search_filter)

    if city:
        query = query.filter(Supplier.city.ilike(f'%{city}%'))
    if is_active is not None:
        query = query.filter(Supplier.is_active == (is_active.lower() == 'true'))

    query = query.order_by(Supplier.name.asc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        'suppliers': [s.to_dict() for s in pagination.items],
        'total': pagination.total,
        'page': pagination.page,
        'pages': pagination.pages,
        'per_page': per_page,
    })


@suppliers_bp.route('/<int:supplier_id>', methods=['GET'])
@jwt_required()
def get_supplier(supplier_id):
    """Get supplier details by ID."""
    supplier = Supplier.query.get_or_404(supplier_id)
    data = supplier.to_dict()
    data['address'] = supplier.address
    data['notes'] = supplier.notes
    data['gstin'] = supplier.gstin
    return jsonify(data)


@suppliers_bp.route('', methods=['POST'])
@jwt_required()
@require_roles('ADMIN', 'INVENTORY_MANAGER')
def create_supplier():
    """Create a new supplier."""
    data = request.get_json() or {}
    required = ['name', 'code']
    for f in required:
        if not data.get(f):
            return jsonify({'error': f'{f} is required'}), 400

    if Supplier.query.filter_by(code=data['code'].strip().upper()).first():
        return jsonify({'error': f"Supplier code '{data['code']}' already exists"}), 409

    supplier = Supplier(
        name=data['name'].strip(),
        code=data['code'].strip().upper(),
        contact_person=data.get('contact_person'),
        email=data.get('email'),
        phone=data.get('phone'),
        address=data.get('address'),
        city=data.get('city'),
        state=data.get('state'),
        gstin=data.get('gstin'),
        payment_terms=data.get('payment_terms', 'Net 30'),
        lead_time_days=data.get('lead_time_days', 7),
        rating=data.get('rating', 4.0),
        is_active=data.get('is_active', True),
        notes=data.get('notes'),
    )
    db.session.add(supplier)
    db.session.commit()
    log_action('CREATE_SUPPLIER', 'Supplier', supplier.id, f"Created supplier {supplier.name}")
    return jsonify(supplier.to_dict()), 201


@suppliers_bp.route('/<int:supplier_id>', methods=['PUT', 'PATCH'])
@jwt_required()
@require_roles('ADMIN', 'INVENTORY_MANAGER')
def update_supplier(supplier_id):
    """Update supplier details."""
    supplier = Supplier.query.get_or_404(supplier_id)
    data = request.get_json() or {}

    fields = ['name', 'contact_person', 'email', 'phone', 'address',
              'city', 'state', 'gstin', 'payment_terms', 'lead_time_days',
              'rating', 'is_active', 'notes']
    for f in fields:
        if f in data:
            setattr(supplier, f, data[f])

    if 'code' in data and data['code'].strip().upper() != supplier.code:
        existing = Supplier.query.filter_by(code=data['code'].strip().upper()).first()
        if existing:
            return jsonify({'error': 'Supplier code already in use'}), 409
        supplier.code = data['code'].strip().upper()

    db.session.commit()
    log_action('UPDATE_SUPPLIER', 'Supplier', supplier.id, f"Updated supplier {supplier.name}")
    return jsonify(supplier.to_dict())


@suppliers_bp.route('/<int:supplier_id>', methods=['DELETE'])
@jwt_required()
@require_roles('ADMIN')
def delete_supplier(supplier_id):
    """Deactivate supplier."""
    supplier = Supplier.query.get_or_404(supplier_id)
    supplier.is_active = False
    db.session.commit()
    log_action('DEACTIVATE_SUPPLIER', 'Supplier', supplier.id, f"Deactivated supplier {supplier.name}")
    return jsonify({'message': f"Supplier '{supplier.name}' deactivated successfully"})
