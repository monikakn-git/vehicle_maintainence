"""Inventory routes — stock levels and movements."""
import datetime
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from app.extensions import db
from app.models import PartInventory, StockMovement, SparePart, ServiceCenter
from app.auth import require_roles, get_current_user, log_action

inventory_bp = Blueprint('inventory', __name__)


@inventory_bp.route('', methods=['GET'])
@jwt_required()
def list_inventory():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 30, type=int)
    center_id = request.args.get('center_id', type=int)
    low_stock = request.args.get('low_stock', 'false').lower() == 'true'

    query = PartInventory.query.join(SparePart).filter(SparePart.is_active == True)

    if center_id:
        query = query.filter(PartInventory.service_center_id == center_id)
    if low_stock:
        query = query.filter(PartInventory.quantity <= SparePart.reorder_threshold)

    paged = query.order_by(SparePart.name).paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        'items': [inv.to_dict() for inv in paged.items],
        'inventory': [inv.to_dict() for inv in paged.items],
        'total': paged.total,
        'pages': paged.pages,
        'page': paged.page,
    }), 200


@inventory_bp.route('/movements', methods=['GET'])
@jwt_required()
def list_movements():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 30, type=int)
    part_id = request.args.get('part_id', type=int)
    center_id = request.args.get('center_id', type=int)
    mov_type = request.args.get('type', '')

    query = StockMovement.query
    if part_id:
        query = query.filter_by(spare_part_id=part_id)
    if center_id:
        query = query.filter_by(service_center_id=center_id)
    if mov_type:
        query = query.filter_by(movement_type=mov_type)

    paged = query.order_by(StockMovement.movement_date.desc()).paginate(
        page=page, per_page=per_page, error_out=False)

    return jsonify({
        'items': [m.to_dict() for m in paged.items],
        'total': paged.total,
        'pages': paged.pages,
        'page': paged.page,
    }), 200


@inventory_bp.route('/receive', methods=['POST'])
@jwt_required()
@require_roles('ADMIN', 'INVENTORY_MANAGER', 'SERVICE_MANAGER')
def receive_stock():
    """Receive parts into inventory."""
    data = request.get_json()
    required = ['spare_part_id', 'service_center_id', 'quantity']
    for f in required:
        if not data.get(f):
            return jsonify({'error': f'{f} is required'}), 400

    qty = int(data['quantity'])
    if qty <= 0:
        return jsonify({'error': 'Quantity must be positive'}), 400

    user = get_current_user()

    # Get or create inventory record
    inv = PartInventory.query.filter_by(
        spare_part_id=data['spare_part_id'],
        service_center_id=data['service_center_id']
    ).first()

    if not inv:
        inv = PartInventory(
            spare_part_id=data['spare_part_id'],
            service_center_id=data['service_center_id'],
            quantity=0,
        )
        db.session.add(inv)

    inv.quantity += qty
    inv.last_restocked = datetime.datetime.now()

    # Record movement
    movement = StockMovement(
        spare_part_id=data['spare_part_id'],
        service_center_id=data['service_center_id'],
        movement_type='RECEIVED',
        quantity=qty,
        unit_cost=data.get('unit_cost'),
        reason=data.get('reason', 'Stock receipt'),
        performed_by=user.full_name if user else 'System',
        batch_number=data.get('batch_number', ''),
    )
    db.session.add(movement)

    # Resolve any low-stock alerts
    from app.models import Alert
    dedup = f'LOWSTOCK_{data["spare_part_id"]}_{data["service_center_id"]}'
    Alert.query.filter_by(dedup_key=dedup, is_resolved=False).update({
        'is_resolved': True,
        'resolved_at': datetime.datetime.now(),
    })

    log_action('RECEIVE_STOCK', 'INVENTORY', inv.id, f'Received {qty} units of part {data["spare_part_id"]}')
    db.session.commit()
    return jsonify(inv.to_dict()), 200


@inventory_bp.route('/issue', methods=['POST'])
@jwt_required()
@require_roles('ADMIN', 'INVENTORY_MANAGER', 'SERVICE_MANAGER', 'MECHANIC')
def issue_stock():
    """Issue parts from inventory (linked to a service record)."""
    data = request.get_json()
    required = ['spare_part_id', 'service_center_id', 'quantity']
    for f in required:
        if not data.get(f) and data.get(f) != 0:
            return jsonify({'error': f'{f} is required'}), 400

    qty = int(data['quantity'])
    if qty <= 0:
        return jsonify({'error': 'Quantity must be positive'}), 400

    user = get_current_user()

    inv = PartInventory.query.filter_by(
        spare_part_id=data['spare_part_id'],
        service_center_id=data['service_center_id']
    ).with_for_update().first()

    if not inv:
        return jsonify({'error': 'No inventory record found at this location'}), 404

    if inv.quantity < qty:
        return jsonify({
            'error': f'Insufficient stock. Available: {inv.quantity}, Requested: {qty}'
        }), 409

    inv.quantity -= qty

    movement = StockMovement(
        spare_part_id=data['spare_part_id'],
        service_center_id=data['service_center_id'],
        movement_type='ISSUED',
        quantity=qty,
        reference_id=data.get('service_record_id'),
        reference_type='SERVICE_RECORD' if data.get('service_record_id') else None,
        reason=data.get('reason', 'Issued for service'),
        performed_by=user.full_name if user else 'System',
    )
    db.session.add(movement)

    # Check if now low stock and create alert
    part = SparePart.query.get(data['spare_part_id'])
    if part and inv.quantity <= part.reorder_threshold:
        from app.models import Alert
        dedup = f'LOWSTOCK_{data["spare_part_id"]}_{data["service_center_id"]}'
        existing = Alert.query.filter_by(dedup_key=dedup, is_resolved=False).first()
        if not existing:
            center = ServiceCenter.query.get(data['service_center_id'])
            db.session.add(Alert(
                alert_type='LOW_STOCK',
                severity='WARNING',
                title=f'Low Stock: {part.name}',
                message=f'Stock level {inv.quantity} is at or below reorder threshold {part.reorder_threshold}'
                        + (f' at {center.name}' if center else ''),
                related_entity_type='SPARE_PART',
                related_entity_id=part.id,
                dedup_key=dedup,
            ))

    log_action('ISSUE_STOCK', 'INVENTORY', inv.id, f'Issued {qty} units of part {data["spare_part_id"]}')
    db.session.commit()
    return jsonify({'message': 'Stock issued', 'remaining': inv.quantity}), 200


@inventory_bp.route('/adjust', methods=['POST'])
@jwt_required()
@require_roles('ADMIN', 'INVENTORY_MANAGER')
def adjust_stock():
    data = request.get_json()
    required = ['spare_part_id', 'service_center_id', 'quantity', 'reason']
    for f in required:
        if data.get(f) is None:
            return jsonify({'error': f'{f} is required'}), 400

    user = get_current_user()
    inv = PartInventory.query.filter_by(
        spare_part_id=data['spare_part_id'],
        service_center_id=data['service_center_id']
    ).with_for_update().first()

    if not inv:
        return jsonify({'error': 'Inventory record not found'}), 404

    new_qty = int(data['quantity'])
    if new_qty < 0:
        return jsonify({'error': 'Quantity cannot be negative'}), 400

    diff = new_qty - inv.quantity
    inv.quantity = new_qty

    movement = StockMovement(
        spare_part_id=data['spare_part_id'],
        service_center_id=data['service_center_id'],
        movement_type='ADJUSTED',
        quantity=diff,
        reason=data['reason'],
        performed_by=user.full_name if user else 'System',
    )
    db.session.add(movement)
    log_action('ADJUST_STOCK', 'INVENTORY', inv.id, f'Adjusted stock by {diff}')
    db.session.commit()
    return jsonify(inv.to_dict()), 200
