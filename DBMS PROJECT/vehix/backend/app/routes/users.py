"""User management routes."""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from sqlalchemy import or_
from werkzeug.security import generate_password_hash
from app.extensions import db
from app.models import User
from app.auth import require_roles, log_action

users_bp = Blueprint('users', __name__)


@users_bp.route('', methods=['GET'])
@jwt_required()
@require_roles('ADMIN', 'FLEET_MANAGER')
def list_users():
    """List system users with filters."""
    page = request.args.get('page', 1, type=int)
    per_page = min(request.args.get('per_page', 20, type=int), 100)
    search = request.args.get('search', '').strip()
    role = request.args.get('role')
    is_active = request.args.get('is_active')

    query = User.query

    if search:
        search_filter = or_(
            User.username.ilike(f'%{search}%'),
            User.full_name.ilike(f'%{search}%'),
            User.email.ilike(f'%{search}%'),
        )
        query = query.filter(search_filter)

    if role:
        query = query.filter(User.role == role)
    if is_active is not None:
        query = query.filter(User.is_active == (is_active.lower() == 'true'))

    query = query.order_by(User.full_name.asc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    users_data = []
    for u in pagination.items:
        users_data.append({
            'id': u.id,
            'username': u.username,
            'email': u.email,
            'full_name': u.full_name,
            'role': u.role,
            'is_active': u.is_active,
            'phone': u.phone,
            'avatar_url': u.avatar_url,
            'last_login': u.last_login.isoformat() if u.last_login else None,
            'created_at': u.created_at.isoformat() if u.created_at else None,
        })

    return jsonify({
        'users': users_data,
        'total': pagination.total,
        'page': pagination.page,
        'pages': pagination.pages,
        'per_page': per_page,
    })


@users_bp.route('/<int:user_id>', methods=['GET'])
@jwt_required()
@require_roles('ADMIN', 'FLEET_MANAGER')
def get_user(user_id):
    """Get single user profile."""
    u = User.query.get_or_404(user_id)
    return jsonify({
        'id': u.id,
        'username': u.username,
        'email': u.email,
        'full_name': u.full_name,
        'role': u.role,
        'is_active': u.is_active,
        'phone': u.phone,
        'avatar_url': u.avatar_url,
        'last_login': u.last_login.isoformat() if u.last_login else None,
        'created_at': u.created_at.isoformat() if u.created_at else None,
    })


@users_bp.route('', methods=['POST'])
@jwt_required()
@require_roles('ADMIN')
def create_user():
    """Create new system user."""
    data = request.get_json() or {}
    required = ['username', 'email', 'password', 'full_name', 'role']
    for f in required:
        if not data.get(f):
            return jsonify({'error': f'{f} is required'}), 400

    if User.query.filter_by(username=data['username'].strip()).first():
        return jsonify({'error': 'Username already exists'}), 409
    if User.query.filter_by(email=data['email'].strip().lower()).first():
        return jsonify({'error': 'Email already registered'}), 409

    u = User(
        username=data['username'].strip(),
        email=data['email'].strip().lower(),
        password_hash=generate_password_hash(data['password']),
        full_name=data['full_name'].strip(),
        role=data['role'],
        phone=data.get('phone'),
        is_active=data.get('is_active', True),
    )
    db.session.add(u)
    db.session.commit()
    log_action('CREATE_USER', 'User', u.id, f"Created user {u.username} with role {u.role}")

    return jsonify({
        'id': u.id,
        'username': u.username,
        'email': u.email,
        'full_name': u.full_name,
        'role': u.role,
        'is_active': u.is_active,
    }), 201


@users_bp.route('/<int:user_id>', methods=['PUT', 'PATCH'])
@jwt_required()
@require_roles('ADMIN')
def update_user(user_id):
    """Update user information."""
    u = User.query.get_or_404(user_id)
    data = request.get_json() or {}

    if 'full_name' in data:
        u.full_name = data['full_name'].strip()
    if 'role' in data:
        u.role = data['role']
    if 'phone' in data:
        u.phone = data['phone']
    if 'is_active' in data:
        u.is_active = data['is_active']
    if 'password' in data and data['password']:
        u.password_hash = generate_password_hash(data['password'])

    db.session.commit()
    log_action('UPDATE_USER', 'User', u.id, f"Updated user {u.username}")

    return jsonify({
        'id': u.id,
        'username': u.username,
        'email': u.email,
        'full_name': u.full_name,
        'role': u.role,
        'is_active': u.is_active,
    })


@users_bp.route('/<int:user_id>', methods=['DELETE'])
@jwt_required()
@require_roles('ADMIN')
def delete_user(user_id):
    """Deactivate user account."""
    u = User.query.get_or_404(user_id)
    u.is_active = False
    db.session.commit()
    log_action('DEACTIVATE_USER', 'User', u.id, f"Deactivated user {u.username}")
    return jsonify({'message': f"User '{u.username}' deactivated successfully"})
