"""Vehicle usage and telemetry routes."""
from datetime import datetime, date
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from sqlalchemy import func
from app.extensions import db
from app.models import VehicleUsage, Vehicle
from app.auth import get_current_user, require_roles, log_action

usage_bp = Blueprint('usage', __name__)


@usage_bp.route('', methods=['GET'])
@jwt_required()
def list_usage():
    """List vehicle usage logs with filters and pagination."""
    page = request.args.get('page', 1, type=int)
    per_page = min(request.args.get('per_page', 30, type=int), 100)
    vehicle_id = request.args.get('vehicle_id', type=int)
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')

    query = VehicleUsage.query

    user = get_current_user()
    if user and user.role == 'VEHICLE_OWNER':
        query = query.join(Vehicle).join(Vehicle.owner).filter_by(user_id=user.id)

    if vehicle_id:
        query = query.filter(VehicleUsage.vehicle_id == vehicle_id)
    if start_date:
        query = query.filter(VehicleUsage.recorded_date >= start_date)
    if end_date:
        query = query.filter(VehicleUsage.recorded_date <= end_date)

    query = query.order_by(VehicleUsage.recorded_date.desc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        'usage_records': [u.to_dict() for u in pagination.items],
        'total': pagination.total,
        'page': pagination.page,
        'pages': pagination.pages,
        'per_page': per_page,
    })


@usage_bp.route('/<int:usage_id>', methods=['GET'])
@jwt_required()
def get_usage(usage_id):
    """Get single usage log."""
    usage = VehicleUsage.query.get_or_404(usage_id)
    return jsonify(usage.to_dict())


@usage_bp.route('', methods=['POST'])
@jwt_required()
def record_usage():
    """Record a daily vehicle usage / odometer reading."""
    data = request.get_json() or {}
    vehicle_id = data.get('vehicle_id')
    odometer_reading = data.get('odometer_reading')
    recorded_date_str = data.get('recorded_date')

    if not vehicle_id or odometer_reading is None:
        return jsonify({'error': 'vehicle_id and odometer_reading are required'}), 400

    vehicle = Vehicle.query.get_or_404(vehicle_id)

    if recorded_date_str:
        try:
            recorded_date = datetime.strptime(recorded_date_str, '%Y-%m-%d').date()
        except ValueError:
            return jsonify({'error': 'Invalid date format, use YYYY-MM-DD'}), 400
    else:
        recorded_date = date.today()

    # Calculate distance traveled from previous reading
    last_reading = VehicleUsage.query.filter(
        VehicleUsage.vehicle_id == vehicle_id,
        VehicleUsage.recorded_date < recorded_date
    ).order_by(VehicleUsage.recorded_date.desc()).first()

    distance_traveled = data.get('distance_traveled')
    if distance_traveled is None and last_reading:
        distance_traveled = max(0, odometer_reading - last_reading.odometer_reading)

    # Check for existing reading on same date
    existing = VehicleUsage.query.filter_by(vehicle_id=vehicle_id, recorded_date=recorded_date).first()
    if existing:
        existing.odometer_reading = odometer_reading
        existing.distance_traveled = distance_traveled
        existing.engine_hours = data.get('engine_hours', existing.engine_hours)
        existing.fuel_consumed = data.get('fuel_consumed', existing.fuel_consumed)
        existing.usage_category = data.get('usage_category', existing.usage_category)
        existing.notes = data.get('notes', existing.notes)
        record = existing
    else:
        record = VehicleUsage(
            vehicle_id=vehicle_id,
            recorded_date=recorded_date,
            odometer_reading=odometer_reading,
            distance_traveled=distance_traveled,
            engine_hours=data.get('engine_hours'),
            usage_category=data.get('usage_category', 'MIXED'),
            fuel_consumed=data.get('fuel_consumed'),
            notes=data.get('notes'),
        )
        db.session.add(record)

    # Update vehicle's current odometer if new reading is higher
    if odometer_reading > (vehicle.current_odometer or 0):
        vehicle.current_odometer = odometer_reading

    db.session.commit()
    log_action('RECORD_USAGE', 'VehicleUsage', record.id, f"Recorded usage for vehicle {vehicle.registration_number}")
    return jsonify(record.to_dict()), 201


@usage_bp.route('/vehicle/<int:vehicle_id>/trends', methods=['GET'])
@jwt_required()
def get_usage_trends(vehicle_id):
    """Get vehicle mileage and fuel history trends."""
    vehicle = Vehicle.query.get_or_404(vehicle_id)
    records = VehicleUsage.query.filter_by(vehicle_id=vehicle_id)\
        .order_by(VehicleUsage.recorded_date.desc()).limit(30).all()
    records.reverse()

    return jsonify({
        'vehicle_id': vehicle.id,
        'registration_number': vehicle.registration_number,
        'readings': [r.to_dict() for r in records],
        'summary': {
            'total_distance': sum(r.distance_traveled or 0 for r in records),
            'total_fuel': sum(float(r.fuel_consumed or 0) for r in records),
            'current_odometer': vehicle.current_odometer,
        }
    })
