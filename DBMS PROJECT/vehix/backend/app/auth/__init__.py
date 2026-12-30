"""Authentication utilities."""
from functools import wraps
from flask import jsonify, request
from flask_jwt_extended import verify_jwt_in_request, get_jwt_identity
from app.models import User

ROLE_HIERARCHY = {
    'ADMIN': 6,
    'FLEET_MANAGER': 5,
    'SERVICE_MANAGER': 4,
    'INVENTORY_MANAGER': 3,
    'MECHANIC': 2,
    'VEHICLE_OWNER': 1,
}

ROLE_PERMISSIONS = {
    'ADMIN': ['*'],
    'FLEET_MANAGER': [
        'vehicles:read', 'vehicles:write',
        'owners:read', 'owners:write',
        'usage:read', 'usage:write',
        'maintenance:read', 'maintenance:write',
        'predictions:read', 'predictions:write',
        'service_records:read',
        'reports:read',
        'alerts:read', 'alerts:write',
        'components:read',
        'spare_parts:read',
        'documents:read', 'documents:write',
        'service_centers:read',
        'mechanics:read',
    ],
    'SERVICE_MANAGER': [
        'vehicles:read',
        'service_records:read', 'service_records:write',
        'maintenance:read', 'maintenance:write',
        'service_centers:read', 'service_centers:write',
        'mechanics:read', 'mechanics:write',
        'components:read',
        'spare_parts:read',
        'inventory:read', 'inventory:write',
        'parts_replacements:read', 'parts_replacements:write',
        'predictions:read',
        'reports:read',
        'alerts:read', 'alerts:write',
        'documents:read', 'documents:write',
    ],
    'MECHANIC': [
        'vehicles:read',
        'service_records:read', 'service_records:update_own',
        'maintenance:read',
        'components:read',
        'spare_parts:read',
        'inventory:read',
        'parts_replacements:read', 'parts_replacements:write',
        'inspection_outcomes:write',
    ],
    'INVENTORY_MANAGER': [
        'spare_parts:read', 'spare_parts:write',
        'inventory:read', 'inventory:write',
        'suppliers:read', 'suppliers:write',
        'stock_movements:read', 'stock_movements:write',
        'vehicles:read',
        'reports:read',
        'alerts:read', 'alerts:write',
    ],
    'VEHICLE_OWNER': [
        'vehicles:read_own',
        'service_records:read_own',
        'maintenance:read_own',
        'documents:read_own', 'documents:write_own',
        'alerts:read_own',
    ],
}


def get_current_user():
    """Get the current authenticated user from JWT."""
    user_id = get_jwt_identity()
    return User.query.filter_by(id=user_id, is_active=True).first()


def can_access_vehicle(user, vehicle):
    """Return whether a user may access a vehicle and its related records."""
    if not user or not vehicle:
        return False
    if user.role != 'VEHICLE_OWNER':
        return True

    from app.models import Owner
    return Owner.query.filter_by(id=vehicle.owner_id, user_id=user.id).first() is not None


def require_auth(f):
    """Require valid JWT authentication."""
    @wraps(f)
    def decorated(*args, **kwargs):
        verify_jwt_in_request()
        user = get_current_user()
        if not user:
            return jsonify({'error': 'User not found or inactive'}), 401
        return f(*args, **kwargs)
    return decorated


def require_roles(*roles):
    """Require one of the specified roles."""
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            verify_jwt_in_request()
            user = get_current_user()
            if not user:
                return jsonify({'error': 'User not found or inactive'}), 401
            if user.role not in roles and user.role != 'ADMIN':
                return jsonify({'error': 'Insufficient permissions', 'required_roles': list(roles)}), 403
            return f(*args, **kwargs)
        return decorated
    return decorator


def require_min_role(min_role):
    """Require at least the given role level."""
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            verify_jwt_in_request()
            user = get_current_user()
            if not user:
                return jsonify({'error': 'User not found or inactive'}), 401
            user_level = ROLE_HIERARCHY.get(user.role, 0)
            required_level = ROLE_HIERARCHY.get(min_role, 99)
            if user_level < required_level:
                return jsonify({'error': 'Insufficient permissions'}), 403
            return f(*args, **kwargs)
        return decorated
    return decorator


def log_action(action, entity_type=None, entity_id=None, description=None, old_values=None, new_values=None):
    """Record an audit log entry."""
    import json
    from app.models import AuditLog
    from app.extensions import db
    try:
        user_id = get_jwt_identity()
    except Exception:
        user_id = None
    log = AuditLog(
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        old_values=json.dumps(old_values) if old_values else None,
        new_values=json.dumps(new_values) if new_values else None,
        description=description,
        ip_address=request.remote_addr,
        user_agent=request.headers.get('User-Agent', '')[:500],
    )
    db.session.add(log)
