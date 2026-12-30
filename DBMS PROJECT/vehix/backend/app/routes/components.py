"""Components routes."""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from app.extensions import db
from app.models import Component
from app.auth import require_roles, log_action

components_bp = Blueprint('components', __name__)


@components_bp.route('', methods=['GET'])
@jwt_required()
def list_components():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)
    category = request.args.get('category', '')
    search = request.args.get('search', '')

    query = Component.query.filter_by(is_active=True)
    if category:
        query = query.filter_by(category=category)
    if search:
        query = query.filter(Component.name.ilike(f'%{search}%'))

    paged = query.order_by(Component.category, Component.name).paginate(
        page=page, per_page=per_page, error_out=False)

    return jsonify({
        'items': [c.to_dict() for c in paged.items],
        'components': [c.to_dict() for c in paged.items],
        'total': paged.total,
        'pages': paged.pages,
        'page': paged.page,
    }), 200


@components_bp.route('/<int:component_id>', methods=['GET'])
@jwt_required()
def get_component(component_id):
    component = Component.query.get_or_404(component_id)
    return jsonify(component.to_dict()), 200


@components_bp.route('', methods=['POST'])
@jwt_required()
@require_roles('ADMIN', 'FLEET_MANAGER', 'SERVICE_MANAGER')
def create_component():
    data = request.get_json()
    if not data or not data.get('name') or not data.get('category'):
        return jsonify({'error': 'name and category are required'}), 400

    component = Component(
        name=data['name'].strip(),
        category=data['category'],
        compatible_types=data.get('compatible_types', ''),
        service_interval_km=data.get('service_interval_km'),
        service_interval_days=data.get('service_interval_days'),
        typical_lifespan_km=data.get('typical_lifespan_km'),
        typical_lifespan_days=data.get('typical_lifespan_days'),
        criticality=data.get('criticality', 'MEDIUM'),
        notes=data.get('notes', ''),
    )
    db.session.add(component)
    db.session.flush()
    log_action('CREATE', 'COMPONENT', component.id, f'Created component {component.name}')
    db.session.commit()
    return jsonify(component.to_dict()), 201


@components_bp.route('/<int:component_id>', methods=['PUT'])
@jwt_required()
@require_roles('ADMIN', 'FLEET_MANAGER', 'SERVICE_MANAGER')
def update_component(component_id):
    component = Component.query.get_or_404(component_id)
    data = request.get_json()
    if not data:
        return jsonify({'error': 'No data provided'}), 400

    for field in ['name', 'category', 'compatible_types', 'service_interval_km',
                  'service_interval_days', 'typical_lifespan_km', 'typical_lifespan_days',
                  'criticality', 'notes', 'is_active']:
        if field in data:
            setattr(component, field, data[field])

    db.session.commit()
    return jsonify(component.to_dict()), 200
