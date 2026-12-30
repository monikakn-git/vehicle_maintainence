"""Reports and Analytics routes — query-backed aggregations and sanitized CSV export."""
import csv
import io
from datetime import datetime, date, timedelta
from flask import Blueprint, request, jsonify, Response
from flask_jwt_extended import jwt_required
from sqlalchemy import func, desc, case
from app.extensions import db
from app.models import (
    Vehicle, ServiceRecord, PartReplacement, FailurePrediction,
    PartInventory, SparePart, Mechanic, ServiceCenter, StockMovement,
    Component, VehicleUsage, MaintenanceSchedule
)
from app.auth import require_roles

reports_bp = Blueprint('reports', __name__)


def sanitize_csv_cell(val):
    """Sanitize CSV cell against formula injection (CVE-2014-3524)."""
    if val is None:
        return ""
    s = str(val).strip()
    if s and s[0] in ('=', '+', '-', '@', '\t', '\r'):
        return f"'{s}"
    return s


def get_month_expr():
    """Return database-agnostic month expression (MySQL date_format or SQLite strftime)."""
    is_sqlite = db.engine.dialect.name == 'sqlite'
    if is_sqlite:
        return func.strftime('%Y-%m', ServiceRecord.start_date).label('month')
    return func.date_format(ServiceRecord.start_date, '%Y-%m').label('month')


@reports_bp.route('/fleet-summary', methods=['GET'])
@jwt_required()
def fleet_summary():
    """Fleet composition and utilization breakdown."""
    total_vehicles = Vehicle.query.count()

    status_counts = db.session.query(
        Vehicle.status, func.count(Vehicle.id)
    ).group_by(Vehicle.status).all()

    fuel_counts = db.session.query(
        Vehicle.fuel_type, func.count(Vehicle.id)
    ).group_by(Vehicle.fuel_type).all()

    type_counts = db.session.query(
        Vehicle.vehicle_type, func.count(Vehicle.id)
    ).group_by(Vehicle.vehicle_type).all()

    avg_odometer = db.session.query(func.avg(Vehicle.current_odometer)).scalar() or 0

    return jsonify({
        'total_vehicles': total_vehicles,
        'average_odometer': round(float(avg_odometer), 1),
        'by_status': {s or 'UNKNOWN': c for s, c in status_counts},
        'by_fuel_type': {f or 'UNKNOWN': c for f, c in fuel_counts},
        'by_vehicle_type': {t or 'UNKNOWN': c for t, c in type_counts},
    })


@reports_bp.route('/maintenance-costs', methods=['GET'])
@jwt_required()
def maintenance_costs():
    """Cost breakdown over time and by category."""
    months = request.args.get('months', 12, type=int)
    cutoff = datetime.utcnow() - timedelta(days=months * 30)

    month_expr = get_month_expr()

    # Monthly cost breakdown
    monthly_query = db.session.query(
        month_expr,
        func.sum(ServiceRecord.labor_cost).label('labor'),
        func.sum(ServiceRecord.parts_cost).label('parts'),
        func.sum(ServiceRecord.other_charges).label('other'),
        func.sum(ServiceRecord.total_cost).label('total'),
        func.count(ServiceRecord.id).label('job_count')
    ).filter(
        ServiceRecord.start_date >= cutoff,
        ServiceRecord.status == 'COMPLETED'
    ).group_by('month').order_by('month').all()

    # Cost by service type
    service_type_costs = db.session.query(
        ServiceRecord.service_type,
        func.sum(ServiceRecord.total_cost).label('total'),
        func.count(ServiceRecord.id).label('count')
    ).filter(
        ServiceRecord.status == 'COMPLETED'
    ).group_by(ServiceRecord.service_type).all()

    # Top spending vehicles
    top_vehicles = db.session.query(
        Vehicle.id,
        Vehicle.registration_number,
        Vehicle.make,
        Vehicle.model,
        func.sum(ServiceRecord.total_cost).label('total_spent'),
        func.count(ServiceRecord.id).label('service_count')
    ).join(ServiceRecord, ServiceRecord.vehicle_id == Vehicle.id)\
     .filter(ServiceRecord.status == 'COMPLETED')\
     .group_by(Vehicle.id, Vehicle.registration_number, Vehicle.make, Vehicle.model)\
     .order_by(desc('total_spent')).limit(10).all()

    return jsonify({
        'monthly_trends': [
            {
                'month': row.month,
                'labor_cost': float(row.labor or 0),
                'parts_cost': float(row.parts or 0),
                'other_charges': float(row.other or 0),
                'total_cost': float(row.total or 0),
                'job_count': row.job_count,
            }
            for row in monthly_query
        ],
        'by_service_type': [
            {
                'service_type': row.service_type,
                'total_cost': float(row.total or 0),
                'count': row.count,
            }
            for row in service_type_costs
        ],
        'top_spending_vehicles': [
            {
                'vehicle_id': row.id,
                'registration_number': row.registration_number,
                'vehicle_name': f"{row.make} {row.model}",
                'total_spent': float(row.total_spent or 0),
                'service_count': row.service_count,
            }
            for row in top_vehicles
        ]
    })


@reports_bp.route('/predictive-health', methods=['GET'])
@jwt_required()
def predictive_health_report():
    """Predictive failure analytics and component risk distribution."""
    risk_counts = db.session.query(
        FailurePrediction.risk_category,
        func.count(FailurePrediction.id)
    ).filter(FailurePrediction.is_current == True).group_by(FailurePrediction.risk_category).all()

    high_risk_components = db.session.query(
        FailurePrediction.component_id,
        func.count(FailurePrediction.id).label('alert_count'),
        func.avg(FailurePrediction.risk_score).label('avg_risk_score')
    ).filter(
        FailurePrediction.is_current == True,
        FailurePrediction.risk_category.in_(['HIGH', 'CRITICAL'])
    ).group_by(FailurePrediction.component_id).order_by(desc('alert_count')).limit(10).all()

    components_data = []
    for comp_id, cnt, avg_score in high_risk_components:
        c = Component.query.get(comp_id)
        if c:
            components_data.append({
                'component_id': comp_id,
                'component_name': c.name,
                'category': c.category,
                'critical_alerts': cnt,
                'avg_risk_score': round(float(avg_score or 0), 1)
            })

    return jsonify({
        'risk_distribution': {r or 'UNKNOWN': c for r, c in risk_counts},
        'high_risk_components': components_data,
    })


@reports_bp.route('/inventory-valuation', methods=['GET'])
@jwt_required()
def inventory_valuation():
    """Inventory valuation and stock health."""
    total_valuation = db.session.query(
        func.sum(PartInventory.quantity * SparePart.unit_cost)
    ).join(SparePart, PartInventory.spare_part_id == SparePart.id).scalar() or 0

    category_valuation = db.session.query(
        SparePart.category,
        func.sum(PartInventory.quantity).label('total_units'),
        func.sum(PartInventory.quantity * SparePart.unit_cost).label('total_val')
    ).join(PartInventory, PartInventory.spare_part_id == SparePart.id)\
     .group_by(SparePart.category).all()

    low_stock_count = db.session.query(func.count(PartInventory.id))\
        .join(SparePart, PartInventory.spare_part_id == SparePart.id)\
        .filter(PartInventory.quantity <= SparePart.reorder_threshold).scalar() or 0

    return jsonify({
        'total_valuation': round(float(total_valuation), 2),
        'low_stock_items_count': low_stock_count,
        'by_category': [
            {
                'category': row.category,
                'total_units': int(row.total_units or 0),
                'valuation': round(float(row.total_val or 0), 2)
            }
            for row in category_valuation
        ]
    })


@reports_bp.route('/mechanic-workload', methods=['GET'])
@jwt_required()
def mechanic_workload():
    """Mechanics performance and workload report."""
    mechanics = Mechanic.query.filter_by(is_active=True).all()
    results = []
    for m in mechanics:
        completed = ServiceRecord.query.filter_by(mechanic_id=m.id, status='COMPLETED').count()
        in_progress = ServiceRecord.query.filter_by(mechanic_id=m.id, status='IN_PROGRESS').count()
        scheduled = ServiceRecord.query.filter_by(mechanic_id=m.id, status='SCHEDULED').count()
        results.append({
            'mechanic_id': m.id,
            'name': m.name,
            'service_center': m.service_center.name if m.service_center else None,
            'completed_jobs': completed,
            'in_progress_jobs': in_progress,
            'scheduled_jobs': scheduled,
            'status': m.status,
            'shift': m.shift,
        })
    return jsonify({'mechanics': results})


@reports_bp.route('/service-performance', methods=['GET'])
@jwt_required()
def service_performance():
    """Service completion, overdue rates, and duration analytics."""
    total_services = ServiceRecord.query.count()
    completed_services = ServiceRecord.query.filter_by(status='COMPLETED').count()
    in_progress_services = ServiceRecord.query.filter_by(status='IN_PROGRESS').count()

    total_schedules = MaintenanceSchedule.query.count()
    overdue_schedules = MaintenanceSchedule.query.filter_by(status='OVERDUE').count()
    completed_schedules = MaintenanceSchedule.query.filter_by(status='COMPLETED').count()

    completion_rate = (completed_services / total_services * 100) if total_services > 0 else 0
    overdue_rate = (overdue_schedules / total_schedules * 100) if total_schedules > 0 else 0

    return jsonify({
        'total_service_records': total_services,
        'completed_services': completed_services,
        'in_progress_services': in_progress_services,
        'completion_rate_pct': round(completion_rate, 1),
        'total_schedules': total_schedules,
        'overdue_schedules': overdue_schedules,
        'completed_schedules': completed_schedules,
        'overdue_rate_pct': round(overdue_rate, 1),
    })


# ─── Sanitized CSV Export Routes ──────────────────────────────────────────────

@reports_bp.route('/export/maintenance-costs', methods=['GET'])
@jwt_required()
@require_roles('ADMIN', 'FLEET_MANAGER', 'SERVICE_MANAGER')
def export_maintenance_costs_csv():
    """Export completed service maintenance costs as a sanitized CSV file."""
    records = ServiceRecord.query.filter_by(status='COMPLETED')\
        .order_by(ServiceRecord.start_date.desc()).limit(2000).all()

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([
        'Service ID', 'Invoice Number', 'Vehicle Registration', 'Service Type',
        'Date', 'Odometer Reading (KM)', 'Labor Cost (INR)', 'Parts Cost (INR)',
        'Other Charges (INR)', 'Total Cost (INR)', 'Mechanic'
    ])

    for r in records:
        writer.writerow([
            sanitize_csv_cell(r.id),
            sanitize_csv_cell(r.invoice_number or 'N/A'),
            sanitize_csv_cell(r.vehicle.registration_number if r.vehicle else 'N/A'),
            sanitize_csv_cell(r.service_type),
            sanitize_csv_cell(r.start_date.strftime('%Y-%m-%d') if r.start_date else ''),
            sanitize_csv_cell(r.odometer_reading),
            sanitize_csv_cell(float(r.labor_cost or 0)),
            sanitize_csv_cell(float(r.parts_cost or 0)),
            sanitize_csv_cell(float(r.other_charges or 0)),
            sanitize_csv_cell(float(r.total_cost or 0)),
            sanitize_csv_cell(r.mechanic.name if r.mechanic else 'Unassigned'),
        ])

    csv_data = output.getvalue()
    return Response(
        csv_data,
        mimetype='text/csv',
        headers={
            'Content-Disposition': f'attachment; filename=vehix_maintenance_costs_{date.today().isoformat()}.csv'
        }
    )


@reports_bp.route('/export/fleet-summary', methods=['GET'])
@jwt_required()
@require_roles('ADMIN', 'FLEET_MANAGER')
def export_fleet_summary_csv():
    """Export complete vehicle fleet listing as a sanitized CSV file."""
    vehicles = Vehicle.query.order_by(Vehicle.id.asc()).all()

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([
        'Vehicle ID', 'Registration Number', 'VIN', 'Make', 'Model',
        'Year', 'Type', 'Fuel', 'Current Odometer (KM)', 'Status',
        'Owner', 'Service Center'
    ])

    for v in vehicles:
        writer.writerow([
            sanitize_csv_cell(v.id),
            sanitize_csv_cell(v.registration_number),
            sanitize_csv_cell(v.vin or 'N/A'),
            sanitize_csv_cell(v.make),
            sanitize_csv_cell(v.model),
            sanitize_csv_cell(v.year),
            sanitize_csv_cell(v.vehicle_type),
            sanitize_csv_cell(v.fuel_type),
            sanitize_csv_cell(v.current_odometer),
            sanitize_csv_cell(v.status),
            sanitize_csv_cell(v.owner.name if v.owner else 'Unassigned'),
            sanitize_csv_cell(v.service_center.name if v.service_center else 'Unassigned'),
        ])

    csv_data = output.getvalue()
    return Response(
        csv_data,
        mimetype='text/csv',
        headers={
            'Content-Disposition': f'attachment; filename=vehix_fleet_summary_{date.today().isoformat()}.csv'
        }
    )


@reports_bp.route('/export/inventory', methods=['GET'])
@jwt_required()
@require_roles('ADMIN', 'INVENTORY_MANAGER', 'SERVICE_MANAGER')
def export_inventory_csv():
    """Export inventory catalog and balances as a sanitized CSV file."""
    items = PartInventory.query.join(SparePart).all()

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([
        'Part Number', 'Part Name', 'Category', 'Service Center',
        'Quantity In Stock', 'Reorder Threshold', 'Status',
        'Unit Cost (INR)', 'Total Valuation (INR)', 'Bin Location'
    ])

    for inv in items:
        part = inv.spare_part
        is_low = inv.quantity <= (part.reorder_threshold if part else 5)
        tot_val = float(part.unit_cost or 0) * inv.quantity if part else 0
        writer.writerow([
            sanitize_csv_cell(part.part_number if part else 'N/A'),
            sanitize_csv_cell(part.name if part else 'N/A'),
            sanitize_csv_cell(part.category if part else 'N/A'),
            sanitize_csv_cell(inv.location.name if inv.location else 'N/A'),
            sanitize_csv_cell(inv.quantity),
            sanitize_csv_cell(part.reorder_threshold if part else 5),
            sanitize_csv_cell('LOW_STOCK' if is_low else 'OPTIMAL'),
            sanitize_csv_cell(float(part.unit_cost or 0) if part else 0),
            sanitize_csv_cell(round(tot_val, 2)),
            sanitize_csv_cell(inv.bin_location or 'N/A'),
        ])

    csv_data = output.getvalue()
    return Response(
        csv_data,
        mimetype='text/csv',
        headers={
            'Content-Disposition': f'attachment; filename=vehix_inventory_report_{date.today().isoformat()}.csv'
        }
    )
