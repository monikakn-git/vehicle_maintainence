"""Audit logs routes."""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from app.models import AuditLog
from app.auth import require_roles

audit_bp = Blueprint('audit', __name__)


@audit_bp.route('', methods=['GET'])
@jwt_required()
@require_roles('ADMIN')
def list_audit_logs():
    """List system audit logs with filters and pagination."""
    page = request.args.get('page', 1, type=int)
    per_page = min(request.args.get('per_page', 50, type=int), 200)
    user_id = request.args.get('user_id', type=int)
    action = request.args.get('action')
    entity_type = request.args.get('entity_type')

    query = AuditLog.query

    if user_id:
        query = query.filter(AuditLog.user_id == user_id)
    if action:
        query = query.filter(AuditLog.action.ilike(f'%{action}%'))
    if entity_type:
        query = query.filter(AuditLog.entity_type == entity_type)

    query = query.order_by(AuditLog.created_at.desc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        'audit_logs': [log.to_dict() for log in pagination.items],
        'total': pagination.total,
        'page': pagination.page,
        'pages': pagination.pages,
        'per_page': per_page,
    })


@audit_bp.route('/<int:log_id>', methods=['GET'])
@jwt_required()
@require_roles('ADMIN')
def get_audit_log(log_id):
    """Get single audit log entry with full details."""
    log = AuditLog.query.get_or_404(log_id)
    data = log.to_dict()
    data['old_values'] = log.old_values
    data['new_values'] = log.new_values
    data['user_agent'] = log.user_agent
    return jsonify(data)
