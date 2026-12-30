"""Spare parts routes."""
import datetime
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from sqlalchemy import func, or_
from app.extensions import db
from app.models import SparePart, PartInventory, PartReplacement, Vehicle, ServiceRecord, StockMovement
from app.auth import require_roles, log_action, get_current_user

spare_parts_bp = Blueprint('spare_parts', __name__)


@spare_parts_bp.route('/replacements', methods=['GET'])
@jwt_required()
def list_replacements():
    vehicle_id = request.args.get('vehicle_id', type=int)
    part_id = request.args.get('spare_part_id', type=int)
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)

    query = PartReplacement.query
    if vehicle_id:
        query = query.filter_by(vehicle_id=vehicle_id)
    if part_id:
        query = query.filter_by(spare_part_id=part_id)

    paged = query.order_by(PartReplacement.replacement_date.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    return jsonify({
        'items': [r.to_dict() for r in paged.items],
        'total': paged.total,
        'page': paged.page,
        'pages': paged.pages,
    }), 200


@spare_parts_bp.route('/replacements', methods=['POST'])
@jwt_required()
@require_roles('ADMIN', 'FLEET_MANAGER', 'SERVICE_MANAGER', 'MECHANIC')
def create_replacement():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'No data provided'}), 400

    required = ['vehicle_id', 'spare_part_id']
    for f in required:
        if not data.get(f):
            return jsonify({'error': f'{f} is required'}), 400

    vehicle = db.session.get(Vehicle, data['vehicle_id'])
    if not vehicle:
        return jsonify({'error': 'Vehicle not found'}), 404

    part = db.session.get(SparePart, data['spare_part_id'])
    if not part:
        return jsonify({'error': 'Spare part not found'}), 404

    qty = int(data.get('quantity', 1))
    unit_cost = float(data.get('unit_cost', part.unit_cost))
    total_cost = float(data.get('total_cost', unit_cost * qty))

    try:
        rep_date = datetime.date.fromisoformat(data['replacement_date']) if data.get('replacement_date') else datetime.date.today()
    except (ValueError, TypeError):
        rep_date = datetime.date.today()

    replacement = PartReplacement(
        vehicle_id=vehicle.id,
        spare_part_id=part.id,
        component_id=data.get('component_id'),
        service_record_id=data.get('service_record_id'),
        mechanic_id=data.get('mechanic_id'),
        replacement_date=rep_date,
        odometer_reading=data.get('odometer_reading', vehicle.current_odometer),
        quantity=qty,
        unit_cost=unit_cost,
        total_cost=total_cost,
        reason=data.get('reason', 'ROUTINE'),
        notes=data.get('notes', ''),
    )
    db.session.add(replacement)

    # Optional inventory update if center is specified
    svc_record = db.session.get(ServiceRecord, data['service_record_id']) if data.get('service_record_id') else None
    center_id = data.get('service_center_id') or (svc_record.service_center_id if svc_record else None)

    if center_id:
        inv = PartInventory.query.filter_by(spare_part_id=part.id, service_center_id=center_id).first()
        if inv and inv.quantity >= qty:
            inv.quantity -= qty
            movement = StockMovement(
                spare_part_id=part.id,
                service_center_id=center_id,
                movement_type='ISSUED',
                quantity=qty,
                reference_id=data.get('service_record_id'),
                reference_type='SERVICE_RECORD' if data.get('service_record_id') else None,
                reason=f'Issued for replacement on {vehicle.registration_number}',
                performed_by=get_current_user().full_name if get_current_user() else 'System',
            )
            db.session.add(movement)

    db.session.flush()
    log_action('CREATE', 'PART_REPLACEMENT', replacement.id, f'Recorded part replacement for {vehicle.registration_number}')
    db.session.commit()
    return jsonify(replacement.to_dict()), 201


@spare_parts_bp.route('', methods=['GET'])
@jwt_required()
def list_parts():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    search = request.args.get('search', '')
    category = request.args.get('category', '')
    low_stock = request.args.get('low_stock', 'false').lower() == 'true'

    query = SparePart.query.filter_by(is_active=True)
    if search:
        query = query.filter(or_(
            SparePart.name.ilike(f'%{search}%'),
            SparePart.part_number.ilike(f'%{search}%'),
            SparePart.brand.ilike(f'%{search}%'),
        ))
    if category:
        query = query.filter_by(category=category)

    if low_stock:
        # Subquery for total stock
        stock_subq = db.session.query(
            PartInventory.spare_part_id,
            func.sum(PartInventory.quantity).label('total_qty')
        ).group_by(PartInventory.spare_part_id).subquery()

        query = query.outerjoin(
            stock_subq, SparePart.id == stock_subq.c.spare_part_id
        ).filter(
            func.coalesce(stock_subq.c.total_qty, 0) <= SparePart.reorder_threshold
        )

    paged = query.order_by(SparePart.name).paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        'items': [p.to_dict(include_stock=True) for p in paged.items],
        'total': paged.total,
        'pages': paged.pages,
        'page': paged.page,
    }), 200


@spare_parts_bp.route('/<int:part_id>', methods=['GET'])
@jwt_required()
def get_part(part_id):
    part = SparePart.query.get_or_404(part_id)
    data = part.to_dict(include_stock=True)
    data['inventory'] = [inv.to_dict() for inv in part.inventory.all()]
    return jsonify(data), 200


@spare_parts_bp.route('', methods=['POST'])
@jwt_required()
@require_roles('ADMIN', 'FLEET_MANAGER', 'SERVICE_MANAGER', 'INVENTORY_MANAGER')
def create_part():
    data = request.get_json()
    required = ['part_number', 'name', 'category', 'unit_cost']
    for f in required:
        if not data.get(f):
            return jsonify({'error': f'{f} is required'}), 400

    if SparePart.query.filter_by(part_number=data['part_number']).first():
        return jsonify({'error': 'Part number already exists'}), 409

    part = SparePart(
        part_number=data['part_number'].strip().upper(),
        name=data['name'].strip(),
        category=data['category'],
        description=data.get('description', ''),
        unit=data.get('unit', 'piece'),
        unit_cost=float(data['unit_cost']),
        reorder_threshold=int(data.get('reorder_threshold', 5)),
        brand=data.get('brand', '').strip() or None,
        compatible_components=data.get('compatible_components', ''),
        compatible_vehicles=data.get('compatible_vehicles', ''),
    )
    db.session.add(part)
    db.session.flush()
    log_action('CREATE', 'SPARE_PART', part.id, f'Created part {part.part_number}')
    db.session.commit()
    return jsonify(part.to_dict()), 201


@spare_parts_bp.route('/<int:part_id>', methods=['PUT'])
@jwt_required()
@require_roles('ADMIN', 'SERVICE_MANAGER', 'INVENTORY_MANAGER')
def update_part(part_id):
    part = SparePart.query.get_or_404(part_id)
    data = request.get_json()
    if not data:
        return jsonify({'error': 'No data provided'}), 400

    for field in ['name', 'category', 'description', 'unit', 'brand',
                  'compatible_components', 'compatible_vehicles', 'is_active']:
        if field in data:
            setattr(part, field, data[field])
    if 'unit_cost' in data:
        part.unit_cost = float(data['unit_cost'])
    if 'reorder_threshold' in data:
        part.reorder_threshold = int(data['reorder_threshold'])

    db.session.commit()
    return jsonify(part.to_dict(include_stock=True)), 200
