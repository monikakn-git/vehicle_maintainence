"""Dashboard routes — all metrics backed by real DB queries."""
from datetime import datetime, timedelta, date
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from sqlalchemy import func, and_, or_, case
from app.extensions import db
from app.models import (
    Vehicle, ServiceRecord, MaintenanceSchedule, FailurePrediction,
    Mechanic, SparePart, PartInventory, VehicleDocument, Alert,
    AuditLog, PartReplacement, StockMovement, Owner
)
from app.auth import get_current_user

dashboard_bp = Blueprint('dashboard', __name__)


def get_date_range(period='30d'):
    today = date.today()
    if period == '7d':
        start = today - timedelta(days=7)
    elif period == '30d':
        start = today - timedelta(days=30)
    elif period == '90d':
        start = today - timedelta(days=90)
    elif period == '1y':
        start = today - timedelta(days=365)
    else:
        start = today - timedelta(days=30)
    return start, today


@dashboard_bp.route('/stats', methods=['GET'])
@dashboard_bp.route('/metrics', methods=['GET'])
@jwt_required()
def get_stats():
    period = request.args.get('period', '30d')
    start_date, end_date = get_date_range(period)
    today = date.today()
    user = get_current_user()

    # Vehicle counts
    total_vehicles = Vehicle.query.count()
    in_service = Vehicle.query.filter_by(status='IN_SERVICE').count()

    # Maintenance due (within 14 days)
    due_soon = MaintenanceSchedule.query.filter(
        MaintenanceSchedule.status.in_(['PENDING', 'SCHEDULED']),
        MaintenanceSchedule.due_date <= today + timedelta(days=14),
        MaintenanceSchedule.due_date >= today
    ).count()

    # Overdue maintenance
    overdue = MaintenanceSchedule.query.filter(
        MaintenanceSchedule.status.in_(['PENDING', 'SCHEDULED']),
        MaintenanceSchedule.due_date < today
    ).count()

    # High risk components
    high_risk = FailurePrediction.query.filter(
        FailurePrediction.is_current == True,
        FailurePrediction.risk_category.in_(['HIGH', 'CRITICAL'])
    ).count()

    # Active service jobs
    active_jobs = ServiceRecord.query.filter(
        ServiceRecord.status.in_(['IN_PROGRESS', 'WAITING_PARTS'])
    ).count()

    # Available mechanics
    available_mechanics = Mechanic.query.filter_by(status='AVAILABLE', is_active=True).count()
    total_mechanics = Mechanic.query.filter_by(is_active=True).count()

    # Low stock parts
    low_stock_count = db.session.query(
        func.count(func.distinct(PartInventory.spare_part_id))
    ).join(SparePart, PartInventory.spare_part_id == SparePart.id).filter(
        PartInventory.quantity <= SparePart.reorder_threshold,
        SparePart.is_active == True
    ).scalar() or 0
    inventory_valuation = db.session.query(
        func.sum(PartInventory.quantity * SparePart.unit_cost)
    ).join(SparePart, PartInventory.spare_part_id == SparePart.id).scalar() or 0

    # Total maintenance cost for period
    cost_data = db.session.query(
        func.sum(ServiceRecord.total_cost)
    ).filter(
        ServiceRecord.start_date >= datetime.combine(start_date, datetime.min.time()),
        ServiceRecord.start_date <= datetime.combine(end_date, datetime.max.time()),
        ServiceRecord.status == 'COMPLETED'
    ).scalar() or 0

    # Expiring documents (within 30 days)
    expiring_docs = VehicleDocument.query.filter(
        VehicleDocument.expiry_date <= today + timedelta(days=30),
        VehicleDocument.expiry_date >= today,
        VehicleDocument.is_active == True
    ).count()

    # Total owners
    total_owners = Owner.query.filter_by(is_active=True).count()

    # Unread alerts
    unread_alerts = Alert.query.filter_by(is_read=False, is_resolved=False).count()

    return jsonify({
        'total_vehicles': total_vehicles,
        'in_service': in_service,
        'due_soon': due_soon,
        'overdue': overdue,
        'high_risk': high_risk,
        'active_jobs': active_jobs,
        'available_mechanics': available_mechanics,
        'total_mechanics': total_mechanics,
        'low_stock_count': int(low_stock_count),
        'maintenance_cost': float(cost_data),
        'expiring_docs': expiring_docs,
        'total_owners': total_owners,
        'unread_alerts': unread_alerts,
        'period': period,
        'fleet': {
            'total': total_vehicles,
            'active': max(0, total_vehicles - in_service),
            'in_maintenance': in_service,
        },
        'predictions': {
            'critical_count': high_risk,
            'high_count': high_risk,
        },
        'maintenance': {
            'scheduled_count': due_soon,
            'overdue_count': overdue,
            'active_work_orders': active_jobs,
        },
        'inventory': {
            'low_stock_items': int(low_stock_count),
            'total_valuation': float(inventory_valuation),
        }
    }), 200


@dashboard_bp.route('/maintenance-by-status', methods=['GET'])
@jwt_required()
def maintenance_by_status():
    result = db.session.query(
        MaintenanceSchedule.status,
        func.count(MaintenanceSchedule.id).label('count')
    ).group_by(MaintenanceSchedule.status).all()

    return jsonify([{'status': r.status, 'count': r.count} for r in result]), 200


@dashboard_bp.route('/monthly-costs', methods=['GET'])
@jwt_required()
def monthly_costs():
    """Monthly maintenance expenditure for past 12 months."""
    is_sqlite = db.engine.dialect.name == 'sqlite'
    if is_sqlite:
        year_expr = func.strftime('%Y', ServiceRecord.start_date).label('year')
        month_expr = func.strftime('%m', ServiceRecord.start_date).label('month')
    else:
        year_expr = func.year(ServiceRecord.start_date).label('year')
        month_expr = func.month(ServiceRecord.start_date).label('month')

    rows = db.session.query(
        year_expr,
        month_expr,
        func.sum(ServiceRecord.total_cost).label('total'),
        func.count(ServiceRecord.id).label('count')
    ).filter(
        ServiceRecord.status == 'COMPLETED',
        ServiceRecord.start_date >= datetime.now() - timedelta(days=365)
    ).group_by('year', 'month').order_by('year', 'month').all()

    return jsonify([{
        'year': int(r.year),
        'month': int(r.month),
        'month_label': f"{int(r.year)}-{int(r.month):02d}",
        'total_cost': float(r.total or 0),
        'service_count': r.count
    } for r in rows]), 200


@dashboard_bp.route('/service-volume', methods=['GET'])
@jwt_required()
def service_volume():
    """Service record counts by week for last 8 weeks."""
    is_sqlite = db.engine.dialect.name == 'sqlite'
    if is_sqlite:
        week_expr = func.strftime('%Y-%W', ServiceRecord.start_date).label('week')
    else:
        week_expr = func.yearweek(ServiceRecord.start_date, 1).label('week')

    rows = db.session.query(
        week_expr,
        func.count(ServiceRecord.id).label('count'),
        func.sum(ServiceRecord.total_cost).label('total')
    ).filter(
        ServiceRecord.start_date >= datetime.now() - timedelta(weeks=8)
    ).group_by('week').order_by('week').all()

    return jsonify([{
        'week': str(r.week),
        'count': r.count,
        'total_cost': float(r.total or 0)
    } for r in rows]), 200


@dashboard_bp.route('/risk-distribution', methods=['GET'])
@jwt_required()
def risk_distribution():
    result = db.session.query(
        FailurePrediction.risk_category,
        func.count(FailurePrediction.id).label('count')
    ).filter(
        FailurePrediction.is_current == True
    ).group_by(FailurePrediction.risk_category).all()

    return jsonify([{'risk': r.risk_category, 'count': r.count} for r in result]), 200


@dashboard_bp.route('/inventory-status', methods=['GET'])
@jwt_required()
def inventory_status():
    """Parts grouped by stock level."""
    parts = db.session.query(
        SparePart.id,
        SparePart.name,
        SparePart.part_number,
        SparePart.reorder_threshold,
        func.coalesce(func.sum(PartInventory.quantity), 0).label('total_qty')
    ).outerjoin(PartInventory, SparePart.id == PartInventory.spare_part_id).filter(
        SparePart.is_active == True
    ).group_by(SparePart.id, SparePart.name, SparePart.part_number, SparePart.reorder_threshold).all()

    out_of_stock = sum(1 for p in parts if p.total_qty == 0)
    low_stock = sum(1 for p in parts if 0 < p.total_qty <= p.reorder_threshold)
    adequate = sum(1 for p in parts if p.total_qty > p.reorder_threshold)

    return jsonify({
        'out_of_stock': out_of_stock,
        'low_stock': low_stock,
        'adequate': adequate,
        'total_parts': len(parts),
        'low_stock_items': [{
            'id': p.id,
            'name': p.name,
            'part_number': p.part_number,
            'quantity': int(p.total_qty),
            'reorder_threshold': p.reorder_threshold,
        } for p in parts if p.total_qty <= p.reorder_threshold][:10]
    }), 200


@dashboard_bp.route('/upcoming-maintenance', methods=['GET'])
@jwt_required()
def upcoming_maintenance():
    """Next 14 days of scheduled maintenance."""
    today = date.today()
    items = MaintenanceSchedule.query.filter(
        MaintenanceSchedule.status.in_(['PENDING', 'SCHEDULED']),
        MaintenanceSchedule.due_date.between(today, today + timedelta(days=14))
    ).order_by(MaintenanceSchedule.due_date, MaintenanceSchedule.priority.desc()).limit(20).all()

    return jsonify([item.to_dict() for item in items]), 200


@dashboard_bp.route('/recent-activity', methods=['GET'])
@jwt_required()
def recent_activity():
    """Recent service records and audit log entries."""
    recent_services = ServiceRecord.query.order_by(
        ServiceRecord.created_at.desc()
    ).limit(10).all()

    recent_logs = AuditLog.query.order_by(
        AuditLog.created_at.desc()
    ).limit(10).all()

    return jsonify({
        'recent_services': [s.to_dict() for s in recent_services],
        'recent_logs': [l.to_dict() for l in recent_logs],
    }), 200


@dashboard_bp.route('/critical-alerts', methods=['GET'])
@jwt_required()
def critical_alerts():
    alerts = Alert.query.filter(
        Alert.is_resolved == False,
        Alert.severity.in_(['CRITICAL', 'WARNING'])
    ).order_by(Alert.severity.desc(), Alert.created_at.desc()).limit(15).all()

    return jsonify([a.to_dict() for a in alerts]), 200


@dashboard_bp.route('/top-vehicles-by-cost', methods=['GET'])
@jwt_required()
def top_vehicles_by_cost():
    """Top vehicles by maintenance cost."""
    period = request.args.get('period', '90d')
    start_date, _ = get_date_range(period)

    rows = db.session.query(
        Vehicle.id,
        Vehicle.registration_number,
        Vehicle.make,
        Vehicle.model,
        func.sum(ServiceRecord.total_cost).label('total_cost'),
        func.count(ServiceRecord.id).label('service_count')
    ).join(ServiceRecord, ServiceRecord.vehicle_id == Vehicle.id).filter(
        ServiceRecord.start_date >= datetime.combine(start_date, datetime.min.time()),
        ServiceRecord.status == 'COMPLETED'
    ).group_by(Vehicle.id, Vehicle.registration_number, Vehicle.make, Vehicle.model).order_by(
        func.sum(ServiceRecord.total_cost).desc()
    ).limit(10).all()

    return jsonify([{
        'id': r.id,
        'registration_number': r.registration_number,
        'name': f"{r.make} {r.model}",
        'total_cost': float(r.total_cost or 0),
        'service_count': r.service_count,
    } for r in rows]), 200
