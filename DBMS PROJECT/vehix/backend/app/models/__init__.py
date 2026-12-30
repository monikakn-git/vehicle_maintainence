"""VEHIX Database Models — Core tables plus junction tables."""
from datetime import datetime, timezone
from decimal import Decimal
from sqlalchemy.orm import deferred
from app.extensions import db


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


ID_TYPE = db.BigInteger().with_variant(db.Integer, 'sqlite')


# ─── Junction Tables ──────────────────────────────────────────────────────────

vehicle_components = db.Table(
    'vehicle_components',
    db.Column('vehicle_id', db.BigInteger, db.ForeignKey('vehicles.id', ondelete='CASCADE'), primary_key=True),
    db.Column('component_id', db.BigInteger, db.ForeignKey('components.id', ondelete='CASCADE'), primary_key=True),
    db.Column('installed_date', db.Date, nullable=True),
    db.Column('mileage_at_install', db.Integer, nullable=True),
)

mechanic_skills = db.Table(
    'mechanic_skills',
    db.Column('mechanic_id', db.BigInteger, db.ForeignKey('mechanics.id', ondelete='CASCADE'), primary_key=True),
    db.Column('skill_name', db.String(100), primary_key=True),
)

part_suppliers = db.Table(
    'part_suppliers',
    db.Column('spare_part_id', db.BigInteger, db.ForeignKey('spare_parts.id', ondelete='CASCADE'), primary_key=True),
    db.Column('supplier_id', db.BigInteger, db.ForeignKey('suppliers.id', ondelete='CASCADE'), primary_key=True),
    db.Column('unit_cost', db.Numeric(12, 2), nullable=True),
    db.Column('lead_days', db.Integer, nullable=True),
)


# ─── 1. Users ─────────────────────────────────────────────────────────────────

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(ID_TYPE, primary_key=True, autoincrement=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    full_name = db.Column(db.String(150), nullable=False)
    role = db.Column(db.Enum('ADMIN', 'FLEET_MANAGER', 'SERVICE_MANAGER', 'MECHANIC',
                              'INVENTORY_MANAGER', 'VEHICLE_OWNER', name='user_role'),
                     nullable=False, default='VEHICLE_OWNER')
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    phone = db.Column(db.String(20), nullable=True)
    avatar_url = db.Column(db.String(500), nullable=True)
    last_login = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    # Relationships
    owned_owners = db.relationship('Owner', backref='user_account', lazy='dynamic',
                                    foreign_keys='Owner.user_id')
    audit_logs = db.relationship('AuditLog', backref='acting_user', lazy='dynamic',
                                  foreign_keys='AuditLog.user_id')
    uploaded_documents = db.relationship('VehicleDocument', backref='uploader', lazy='dynamic')

    def to_dict(self, include_sensitive=False):
        data = {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'full_name': self.full_name,
            'role': self.role,
            'is_active': self.is_active,
            'phone': self.phone,
            'avatar_url': self.avatar_url,
            'last_login': self.last_login.isoformat() if self.last_login else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
        return data


# ─── 2. Owners ────────────────────────────────────────────────────────────────

class Owner(db.Model):
    __tablename__ = 'owners'
    id = db.Column(ID_TYPE, primary_key=True, autoincrement=True)
    owner_code = db.Column(db.String(20), unique=True, nullable=True)
    user_id = db.Column(db.BigInteger, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    name = db.Column(db.String(150), nullable=False, index=True)
    email = db.Column(db.String(120), nullable=True)
    phone = db.Column(db.String(20), nullable=True)
    address = db.Column(db.Text, nullable=True)
    city = db.Column(db.String(100), nullable=True)
    state = db.Column(db.String(100), nullable=True)
    pincode = db.Column(db.String(20), nullable=True)
    owner_type = db.Column(db.Enum('INDIVIDUAL', 'CORPORATE', 'FLEET', name='owner_type'),
                            default='INDIVIDUAL', nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    vehicles = db.relationship('Vehicle', backref='owner', lazy='dynamic',
                                foreign_keys='Vehicle.owner_id')

    def to_dict(self):
        return {
            'id': self.id,
            'owner_code': self.owner_code,
            'user_id': self.user_id,
            'name': self.name,
            'email': self.email,
            'phone': self.phone,
            'address': self.address,
            'city': self.city,
            'state': self.state,
            'pincode': self.pincode,
            'owner_type': self.owner_type,
            'is_active': self.is_active,
            'vehicle_count': self.vehicles.count(),
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


# ─── 3. Vehicles ──────────────────────────────────────────────────────────────

class Vehicle(db.Model):
    __tablename__ = 'vehicles'
    id = db.Column(ID_TYPE, primary_key=True, autoincrement=True)
    vehicle_code = db.Column(db.String(20), unique=True, nullable=True)
    registration_number = db.Column(db.String(30), unique=True, nullable=False, index=True)
    vin = db.Column(db.String(17), unique=True, nullable=True, index=True)
    make = db.Column(db.String(100), nullable=False)
    model = db.Column(db.String(100), nullable=False)
    year = db.Column(db.Integer, nullable=False)
    vehicle_type = db.Column(db.Enum(
        'SEDAN', 'SUV', 'HATCHBACK', 'TRUCK', 'BUS', 'MOTORCYCLE',
        'VAN', 'PICKUP', 'COUPE', 'OTHER', name='vehicle_type'), nullable=False)
    fuel_type = db.Column(db.Enum(
        'PETROL', 'DIESEL', 'CNG', 'ELECTRIC', 'HYBRID', 'LPG', name='fuel_type'),
        nullable=False)
    color = db.Column(db.String(50), nullable=True)
    engine_number = db.Column(db.String(50), nullable=True)
    transmission = db.Column(db.Enum('MANUAL', 'AUTOMATIC', 'CVT', name='transmission'),
                              default='MANUAL')
    owner_id = db.Column(db.BigInteger, db.ForeignKey('owners.id', ondelete='SET NULL'),
                          nullable=True, index=True)
    service_center_id = db.Column(db.BigInteger, db.ForeignKey('service_centers.id', ondelete='SET NULL'),
                                   nullable=True)
    registration_date = db.Column(db.Date, nullable=True)
    current_odometer = db.Column(db.Integer, default=0, nullable=False)
    engine_hours = db.Column(db.Numeric(10, 1), nullable=True)
    status = db.Column(db.Enum('ACTIVE', 'IN_SERVICE', 'MAINTENANCE_DUE', 'OUT_OF_SERVICE', 'INACTIVE', 'ARCHIVED', 'RETIRED', name='vehicle_status'),
                        default='ACTIVE', nullable=False)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    # Relationships
    service_records = db.relationship('ServiceRecord', backref='vehicle', lazy='dynamic',
                                       foreign_keys='ServiceRecord.vehicle_id')
    maintenance_schedules = db.relationship('MaintenanceSchedule', backref='vehicle', lazy='dynamic')
    usage_readings = db.relationship('VehicleUsage', backref='vehicle', lazy='dynamic')
    part_replacements = db.relationship('PartReplacement', backref='vehicle', lazy='dynamic')
    documents = db.relationship('VehicleDocument', backref='vehicle', lazy='dynamic')
    alerts = db.relationship('Alert', backref='vehicle', lazy='dynamic',
                              foreign_keys='Alert.vehicle_id')
    predictions = db.relationship('FailurePrediction', backref='vehicle', lazy='dynamic')
    components = db.relationship('Component', secondary=vehicle_components, lazy='dynamic',
                                  backref=db.backref('vehicles', lazy='dynamic'))

    def to_dict(self, include_stats=False):
        data = {
            'id': self.id,
            'vehicle_code': self.vehicle_code,
            'registration_number': self.registration_number,
            'vin': self.vin,
            'make': self.make,
            'model': self.model,
            'year': self.year,
            'vehicle_type': self.vehicle_type,
            'fuel_type': self.fuel_type,
            'color': self.color,
            'transmission': self.transmission,
            'owner_id': self.owner_id,
            'owner_name': self.owner.name if self.owner else None,
            'service_center_id': self.service_center_id,
            'registration_date': self.registration_date.isoformat() if self.registration_date else None,
            'current_odometer': self.current_odometer,
            'status': self.status,
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_stats:
            data['service_count'] = self.service_records.count()
            data['schedule_count'] = self.maintenance_schedules.count()
        return data


# ─── 4. Service Centers ───────────────────────────────────────────────────────

class ServiceCenter(db.Model):
    __tablename__ = 'service_centers'
    id = db.Column(ID_TYPE, primary_key=True, autoincrement=True)
    name = db.Column(db.String(150), nullable=False)
    code = db.Column(db.String(20), unique=True, nullable=False)
    address = db.Column(db.Text, nullable=True)
    city = db.Column(db.String(100), nullable=True)
    state = db.Column(db.String(100), nullable=True)
    phone = db.Column(db.String(20), nullable=True)
    email = db.Column(db.String(120), nullable=True)
    capacity = db.Column(db.Integer, default=10, nullable=False)  # bays/slots
    operating_hours = db.Column(db.String(100), nullable=True)
    manager_name = db.Column(db.String(150), nullable=True)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    specializations = db.Column(db.Text, nullable=True)  # comma-separated
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    mechanics = db.relationship('Mechanic', backref='service_center', lazy='dynamic')
    service_records = db.relationship('ServiceRecord', backref='service_center', lazy='dynamic')
    vehicles = db.relationship('Vehicle', backref='service_center', lazy='dynamic',
                                foreign_keys='Vehicle.service_center_id')
    inventory = db.relationship('PartInventory', backref='location', lazy='dynamic')

    def to_dict(self, include_stats=False):
        data = {
            'id': self.id,
            'name': self.name,
            'code': self.code,
            'address': self.address,
            'city': self.city,
            'state': self.state,
            'phone': self.phone,
            'email': self.email,
            'capacity': self.capacity,
            'operating_hours': self.operating_hours,
            'manager_name': self.manager_name,
            'is_active': self.is_active,
            'specializations': self.specializations,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
        if include_stats:
            data['mechanic_count'] = self.mechanics.count()
            data['active_jobs'] = self.service_records.filter_by(status='IN_PROGRESS').count()
        return data


# ─── 5. Mechanics ─────────────────────────────────────────────────────────────

class Mechanic(db.Model):
    __tablename__ = 'mechanics'
    id = db.Column(ID_TYPE, primary_key=True, autoincrement=True)
    employee_id = db.Column(db.String(30), unique=True, nullable=False)
    name = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(120), nullable=True)
    phone = db.Column(db.String(20), nullable=True)
    service_center_id = db.Column(db.BigInteger, db.ForeignKey('service_centers.id', ondelete='SET NULL'),
                                   nullable=True)
    specialization = db.Column(db.String(200), nullable=True)
    experience_years = db.Column(db.Integer, default=0)
    status = db.Column(db.Enum('AVAILABLE', 'BUSY', 'ON_LEAVE', 'INACTIVE', name='mechanic_status'),
                        default='AVAILABLE', nullable=False)
    shift = db.Column(db.Enum('MORNING', 'AFTERNOON', 'EVENING', 'NIGHT', name='shift_type'),
                       default='MORNING')
    max_jobs_per_day = db.Column(db.Integer, default=4)
    hourly_rate = db.Column(db.Numeric(8, 2), nullable=True)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    service_records = db.relationship('ServiceRecord', backref='mechanic', lazy='dynamic',
                                       foreign_keys='ServiceRecord.mechanic_id')
    part_replacements = db.relationship('PartReplacement', backref='mechanic', lazy='dynamic',
                                         foreign_keys='PartReplacement.mechanic_id')

    def to_dict(self):
        return {
            'id': self.id,
            'employee_id': self.employee_id,
            'name': self.name,
            'email': self.email,
            'phone': self.phone,
            'service_center_id': self.service_center_id,
            'service_center_name': self.service_center.name if self.service_center else None,
            'specialization': self.specialization,
            'experience_years': self.experience_years,
            'status': self.status,
            'shift': self.shift,
            'max_jobs_per_day': self.max_jobs_per_day,
            'hourly_rate': float(self.hourly_rate) if self.hourly_rate else None,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


# ─── 6. Components ────────────────────────────────────────────────────────────

class Component(db.Model):
    __tablename__ = 'components'
    id = db.Column(ID_TYPE, primary_key=True, autoincrement=True)
    name = db.Column(db.String(150), nullable=False)
    category = db.Column(db.Enum(
        'ENGINE', 'TRANSMISSION', 'BRAKES', 'ELECTRICAL', 'SUSPENSION',
        'COOLING', 'EXHAUST', 'FUEL', 'STEERING', 'BODY', 'TYRES', 'OTHER',
        name='component_category'), nullable=False)
    compatible_types = db.Column(db.String(500), nullable=True)  # CSV of vehicle types
    service_interval_km = db.Column(db.Integer, nullable=True)   # km interval
    service_interval_days = db.Column(db.Integer, nullable=True)  # days interval
    typical_lifespan_km = db.Column(db.Integer, nullable=True)
    typical_lifespan_days = db.Column(db.Integer, nullable=True)
    criticality = db.Column(db.Enum('LOW', 'MEDIUM', 'HIGH', 'CRITICAL', name='criticality'),
                             default='MEDIUM')
    notes = db.Column(db.Text, nullable=True)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    part_replacements = db.relationship('PartReplacement', backref='component', lazy='dynamic')
    predictions = db.relationship('FailurePrediction', backref='component', lazy='dynamic')
    maintenance_schedules = db.relationship('MaintenanceSchedule', backref='component', lazy='dynamic',
                                             foreign_keys='MaintenanceSchedule.component_id')

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'category': self.category,
            'compatible_types': self.compatible_types,
            'service_interval_km': self.service_interval_km,
            'service_interval_days': self.service_interval_days,
            'typical_lifespan_km': self.typical_lifespan_km,
            'typical_lifespan_days': self.typical_lifespan_days,
            'criticality': self.criticality,
            'notes': self.notes,
            'is_active': self.is_active,
        }


# ─── 7. Spare Parts ───────────────────────────────────────────────────────────

class SparePart(db.Model):
    __tablename__ = 'spare_parts'
    id = db.Column(ID_TYPE, primary_key=True, autoincrement=True)
    part_number = db.Column(db.String(50), unique=True, nullable=False, index=True)
    name = db.Column(db.String(200), nullable=False)
    category = db.Column(db.Enum(
        'ENGINE', 'TRANSMISSION', 'BRAKES', 'ELECTRICAL', 'SUSPENSION',
        'COOLING', 'EXHAUST', 'FUEL', 'STEERING', 'BODY', 'TYRES',
        'FILTERS', 'FLUIDS', 'BELTS', 'OTHER', name='part_category'), nullable=False)
    description = db.Column(db.Text, nullable=True)
    unit = db.Column(db.String(20), default='piece')
    unit_cost = db.Column(db.Numeric(12, 2), nullable=False)
    reorder_threshold = db.Column(db.Integer, default=5)
    compatible_components = db.Column(db.String(500), nullable=True)
    compatible_vehicles = db.Column(db.String(500), nullable=True)
    brand = db.Column(db.String(100), nullable=True)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    suppliers = db.relationship('Supplier', secondary=part_suppliers, lazy='dynamic',
                                 backref=db.backref('parts', lazy='dynamic'))
    inventory = db.relationship('PartInventory', backref='spare_part', lazy='dynamic')
    stock_movements = db.relationship('StockMovement', backref='spare_part', lazy='dynamic')
    part_replacements = db.relationship('PartReplacement', backref='spare_part', lazy='dynamic')

    def to_dict(self, include_stock=False):
        data = {
            'id': self.id,
            'part_number': self.part_number,
            'name': self.name,
            'category': self.category,
            'description': self.description,
            'unit': self.unit,
            'unit_cost': float(self.unit_cost),
            'reorder_threshold': self.reorder_threshold,
            'brand': self.brand,
            'is_active': self.is_active,
        }
        if include_stock:
            total_stock = db.session.query(
                db.func.sum(PartInventory.quantity)
            ).filter_by(spare_part_id=self.id).scalar() or 0
            data['total_stock'] = int(total_stock)
            data['is_low_stock'] = int(total_stock) <= self.reorder_threshold
        return data


# ─── 8. Service Records ───────────────────────────────────────────────────────

class ServiceRecord(db.Model):
    __tablename__ = 'service_records'
    id = db.Column(ID_TYPE, primary_key=True, autoincrement=True)
    service_code = db.Column(db.String(20), unique=True, nullable=True)
    vehicle_id = db.Column(db.BigInteger, db.ForeignKey('vehicles.id', ondelete='RESTRICT'),
                            nullable=False, index=True)
    service_center_id = db.Column(db.BigInteger, db.ForeignKey('service_centers.id', ondelete='SET NULL'),
                                   nullable=True)
    mechanic_id = db.Column(db.BigInteger, db.ForeignKey('mechanics.id', ondelete='SET NULL'),
                             nullable=True)
    service_type = db.Column(db.Enum(
        'ROUTINE', 'REPAIR', 'INSPECTION', 'EMERGENCY', 'PREVENTIVE',
        'WARRANTY', 'RECALL', name='service_type'), nullable=False)
    reported_problem = db.Column(db.Text, nullable=True)
    inspection_findings = db.Column(db.Text, nullable=True)
    work_performed = db.Column(db.Text, nullable=True)
    start_date = db.Column(db.DateTime, nullable=False)
    completion_date = db.Column(db.DateTime, nullable=True)
    odometer_reading = db.Column(db.Integer, nullable=False)
    labor_cost = db.Column(db.Numeric(10, 2), default=0)
    parts_cost = db.Column(db.Numeric(10, 2), default=0)
    other_charges = db.Column(db.Numeric(10, 2), default=0)
    total_cost = db.Column(db.Numeric(10, 2), default=0)
    status = db.Column(db.Enum(
        'SCHEDULED', 'IN_PROGRESS', 'WAITING_PARTS', 'COMPLETED', 'CANCELLED',
        name='service_status'), default='SCHEDULED', nullable=False)
    next_service_date = db.Column(db.Date, nullable=True)
    next_service_km = db.Column(db.Integer, nullable=True)
    notes = db.Column(db.Text, nullable=True)
    invoice_number = db.Column(db.String(50), nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    part_replacements = db.relationship('PartReplacement', backref='service_record', lazy='dynamic')
    inspection_outcomes = db.relationship('InspectionOutcome', backref='service_record', lazy='dynamic')

    def calculate_total(self):
        self.total_cost = (
            (self.labor_cost or 0) +
            (self.parts_cost or 0) +
            (self.other_charges or 0)
        )

    def to_dict(self):
        return {
            'id': self.id,
            'service_code': self.service_code,
            'vehicle_id': self.vehicle_id,
            'vehicle_reg': self.vehicle.registration_number if self.vehicle else None,
            'vehicle_name': f"{self.vehicle.make} {self.vehicle.model}" if self.vehicle else None,
            'service_center_id': self.service_center_id,
            'service_center_name': self.service_center.name if self.service_center else None,
            'mechanic_id': self.mechanic_id,
            'mechanic_name': self.mechanic.name if self.mechanic else None,
            'service_type': self.service_type,
            'reported_problem': self.reported_problem,
            'inspection_findings': self.inspection_findings,
            'work_performed': self.work_performed,
            'start_date': self.start_date.isoformat() if self.start_date else None,
            'completion_date': self.completion_date.isoformat() if self.completion_date else None,
            'odometer_reading': self.odometer_reading,
            'labor_cost': float(self.labor_cost or 0),
            'parts_cost': float(self.parts_cost or 0),
            'other_charges': float(self.other_charges or 0),
            'total_cost': float(self.total_cost or 0),
            'status': self.status,
            'next_service_date': self.next_service_date.isoformat() if self.next_service_date else None,
            'next_service_km': self.next_service_km,
            'invoice_number': self.invoice_number,
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


# ─── 9. Maintenance Records ───────────────────────────────────────────────────

class MaintenanceRecord(db.Model):
    __tablename__ = 'maintenance_records'
    id = db.Column(ID_TYPE, primary_key=True, autoincrement=True)
    vehicle_id = db.Column(db.BigInteger, db.ForeignKey('vehicles.id', ondelete='RESTRICT'),
                            nullable=False, index=True)
    service_record_id = db.Column(db.BigInteger, db.ForeignKey('service_records.id', ondelete='SET NULL'),
                                   nullable=True)
    maintenance_type = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=True)
    performed_date = db.Column(db.Date, nullable=False)
    odometer_at_service = db.Column(db.Integer, nullable=False)
    next_due_date = db.Column(db.Date, nullable=True)
    next_due_km = db.Column(db.Integer, nullable=True)
    cost = db.Column(db.Numeric(10, 2), default=0)
    performed_by = db.Column(db.String(150), nullable=True)
    status = db.Column(db.Enum('COMPLETED', 'SKIPPED', 'OVERDUE', name='maint_record_status'),
                        default='COMPLETED')
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    vehicle = db.relationship('Vehicle', backref='maintenance_records')
    service_record = db.relationship('ServiceRecord', backref='maintenance_records')

    def to_dict(self):
        return {
            'id': self.id,
            'vehicle_id': self.vehicle_id,
            'service_record_id': self.service_record_id,
            'maintenance_type': self.maintenance_type,
            'description': self.description,
            'performed_date': self.performed_date.isoformat() if self.performed_date else None,
            'odometer_at_service': self.odometer_at_service,
            'next_due_date': self.next_due_date.isoformat() if self.next_due_date else None,
            'next_due_km': self.next_due_km,
            'cost': float(self.cost or 0),
            'performed_by': self.performed_by,
            'status': self.status,
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


# ─── 10. Part Replacements ────────────────────────────────────────────────────

class PartReplacement(db.Model):
    __tablename__ = 'part_replacements'
    id = db.Column(ID_TYPE, primary_key=True, autoincrement=True)
    vehicle_id = db.Column(db.BigInteger, db.ForeignKey('vehicles.id', ondelete='RESTRICT'),
                            nullable=False, index=True)
    component_id = db.Column(db.BigInteger, db.ForeignKey('components.id', ondelete='SET NULL'),
                              nullable=True)
    spare_part_id = db.Column(db.BigInteger, db.ForeignKey('spare_parts.id', ondelete='RESTRICT'),
                               nullable=False)
    service_record_id = db.Column(db.BigInteger, db.ForeignKey('service_records.id', ondelete='SET NULL'),
                                   nullable=True)
    mechanic_id = db.Column(db.BigInteger, db.ForeignKey('mechanics.id', ondelete='SET NULL'),
                             nullable=True)
    replacement_date = db.Column(db.Date, nullable=False)
    odometer_reading = db.Column(db.Integer, nullable=True)
    quantity = db.Column(db.Integer, default=1, nullable=False)
    unit_cost = db.Column(db.Numeric(10, 2), nullable=False)
    total_cost = db.Column(db.Numeric(10, 2), nullable=False)
    reason = db.Column(db.Enum(
        'ROUTINE', 'PREVENTIVE', 'FAILURE', 'DAMAGE', 'WEAR', 'RECALL', 'UPGRADE',
        name='replacement_reason'), default='ROUTINE')
    warranty_months = db.Column(db.Integer, nullable=True)
    warranty_expiry = db.Column(db.Date, nullable=True)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'vehicle_id': self.vehicle_id,
            'vehicle_reg': self.vehicle.registration_number if self.vehicle else None,
            'component_id': self.component_id,
            'component_name': self.component.name if self.component else None,
            'spare_part_id': self.spare_part_id,
            'part_name': self.spare_part.name if self.spare_part else None,
            'part_number': self.spare_part.part_number if self.spare_part else None,
            'service_record_id': self.service_record_id,
            'mechanic_id': self.mechanic_id,
            'mechanic_name': self.mechanic.name if self.mechanic else None,
            'replacement_date': self.replacement_date.isoformat() if self.replacement_date else None,
            'odometer_reading': self.odometer_reading,
            'quantity': self.quantity,
            'unit_cost': float(self.unit_cost),
            'total_cost': float(self.total_cost),
            'reason': self.reason,
            'warranty_months': self.warranty_months,
            'warranty_expiry': self.warranty_expiry.isoformat() if self.warranty_expiry else None,
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


# ─── 11. Vehicle Usage ────────────────────────────────────────────────────────

class VehicleUsage(db.Model):
    __tablename__ = 'vehicle_usage'
    id = db.Column(ID_TYPE, primary_key=True, autoincrement=True)
    vehicle_id = db.Column(db.BigInteger, db.ForeignKey('vehicles.id', ondelete='CASCADE'),
                            nullable=False, index=True)
    recorded_date = db.Column(db.Date, nullable=False)
    odometer_reading = db.Column(db.Integer, nullable=False)
    distance_traveled = db.Column(db.Integer, nullable=True)
    engine_hours = db.Column(db.Numeric(8, 1), nullable=True)
    usage_category = db.Column(db.Enum(
        'CITY', 'HIGHWAY', 'OFF_ROAD', 'MIXED', 'IDLE', name='usage_cat'), default='MIXED')
    fuel_consumed = db.Column(db.Numeric(8, 2), nullable=True)
    notes = db.Column(db.String(500), nullable=True)
    recorded_by = db.Column(db.String(100), nullable=True)
    is_correction = db.Column(db.Boolean, default=False)
    correction_reason = db.Column(db.String(500), nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    __table_args__ = (
        db.UniqueConstraint('vehicle_id', 'recorded_date', name='uq_vehicle_date'),
    )

    def to_dict(self):
        return {
            'id': self.id,
            'vehicle_id': self.vehicle_id,
            'recorded_date': self.recorded_date.isoformat() if self.recorded_date else None,
            'odometer_reading': self.odometer_reading,
            'distance_traveled': self.distance_traveled,
            'engine_hours': float(self.engine_hours) if self.engine_hours else None,
            'usage_category': self.usage_category,
            'fuel_consumed': float(self.fuel_consumed) if self.fuel_consumed else None,
            'notes': self.notes,
            'is_correction': self.is_correction,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


# ─── 12. Maintenance Schedules ────────────────────────────────────────────────

class MaintenanceSchedule(db.Model):
    __tablename__ = 'maintenance_schedules'
    id = db.Column(ID_TYPE, primary_key=True, autoincrement=True)
    vehicle_id = db.Column(db.BigInteger, db.ForeignKey('vehicles.id', ondelete='CASCADE'),
                            nullable=False, index=True)
    component_id = db.Column(db.BigInteger, db.ForeignKey('components.id', ondelete='SET NULL'),
                              nullable=True)
    service_center_id = db.Column(db.BigInteger, db.ForeignKey('service_centers.id', ondelete='SET NULL'),
                                   nullable=True)
    mechanic_id = db.Column(db.BigInteger, db.ForeignKey('mechanics.id', ondelete='SET NULL'),
                             nullable=True)
    task_name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    due_date = db.Column(db.Date, nullable=True)
    due_km = db.Column(db.Integer, nullable=True)
    estimated_duration_hours = db.Column(db.Numeric(4, 1), nullable=True)
    priority = db.Column(db.Enum('LOW', 'MEDIUM', 'HIGH', 'URGENT', name='sched_priority'),
                          default='MEDIUM')
    status = db.Column(db.Enum('PENDING', 'SCHEDULED', 'IN_PROGRESS', 'COMPLETED',
                                'OVERDUE', 'CANCELLED', name='sched_status'),
                        default='PENDING')
    completion_date = db.Column(db.Date, nullable=True)
    completion_notes = db.Column(db.Text, nullable=True)
    recurrence_interval_days = db.Column(db.Integer, nullable=True)
    recurrence_interval_km = db.Column(db.Integer, nullable=True)
    is_personalized = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    assigned_mechanic = db.relationship('Mechanic', backref='scheduled_tasks', lazy='joined',
                                         foreign_keys=[mechanic_id])
    assigned_center = db.relationship('ServiceCenter', backref='scheduled_tasks', lazy='joined',
                                       foreign_keys=[service_center_id])

    def to_dict(self):
        vehicle = self.vehicle
        return {
            'id': self.id,
            'vehicle_id': self.vehicle_id,
            'vehicle_reg': vehicle.registration_number if vehicle else None,
            'vehicle_name': f"{vehicle.make} {vehicle.model}" if vehicle else None,
            'component_id': self.component_id,
            'component_name': self.component.name if self.component else None,
            'service_center_id': self.service_center_id,
            'service_center_name': self.assigned_center.name if self.assigned_center else None,
            'mechanic_id': self.mechanic_id,
            'mechanic_name': self.assigned_mechanic.name if self.assigned_mechanic else None,
            'task_name': self.task_name,
            'description': self.description,
            'due_date': self.due_date.isoformat() if self.due_date else None,
            'due_km': self.due_km,
            'estimated_duration_hours': float(self.estimated_duration_hours) if self.estimated_duration_hours else None,
            'priority': self.priority,
            'status': self.status,
            'completion_date': self.completion_date.isoformat() if self.completion_date else None,
            'completion_notes': self.completion_notes,
            'recurrence_interval_days': self.recurrence_interval_days,
            'recurrence_interval_km': self.recurrence_interval_km,
            'is_personalized': self.is_personalized,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


# ─── 13. Failure Predictions ──────────────────────────────────────────────────

class FailurePrediction(db.Model):
    __tablename__ = 'failure_predictions'
    id = db.Column(ID_TYPE, primary_key=True, autoincrement=True)
    vehicle_id = db.Column(db.BigInteger, db.ForeignKey('vehicles.id', ondelete='CASCADE'),
                            nullable=False, index=True)
    component_id = db.Column(db.BigInteger, db.ForeignKey('components.id', ondelete='CASCADE'),
                              nullable=False)
    risk_category = db.Column(db.Enum('LOW', 'MODERATE', 'HIGH', 'CRITICAL', name='risk_cat'),
                               nullable=False)
    risk_score = db.Column(db.Numeric(5, 2), nullable=True)
    contributing_factors = db.Column(db.Text, nullable=True)  # JSON
    last_service_date = db.Column(db.Date, nullable=True)
    last_service_km = db.Column(db.Integer, nullable=True)
    km_since_last_service = db.Column(db.Integer, nullable=True)
    days_since_last_service = db.Column(db.Integer, nullable=True)
    recommended_action = db.Column(db.Text, nullable=True)
    suggested_service_window = db.Column(db.String(200), nullable=True)
    data_sufficient = db.Column(db.Boolean, default=True)
    assessment_method = db.Column(db.String(100), default='RULE_BASED')
    model_version = db.Column(db.String(50), nullable=True)
    assessed_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    is_current = db.Column(db.Boolean, default=True, nullable=False)

    def to_dict(self):
        import json
        factors = None
        if self.contributing_factors:
            try:
                factors = json.loads(self.contributing_factors)
            except Exception:
                factors = self.contributing_factors
        return {
            'id': self.id,
            'vehicle_id': self.vehicle_id,
            'vehicle_reg': self.vehicle.registration_number if self.vehicle else None,
            'vehicle_name': f"{self.vehicle.make} {self.vehicle.model}" if self.vehicle else None,
            'component_id': self.component_id,
            'component_name': self.component.name if self.component else None,
            'component_category': self.component.category if self.component else None,
            'risk_category': self.risk_category,
            'risk_score': float(self.risk_score) if self.risk_score is not None else None,
            'contributing_factors': factors,
            'last_service_date': self.last_service_date.isoformat() if self.last_service_date else None,
            'last_service_km': self.last_service_km,
            'km_since_last_service': self.km_since_last_service,
            'days_since_last_service': self.days_since_last_service,
            'recommended_action': self.recommended_action,
            'suggested_service_window': self.suggested_service_window,
            'data_sufficient': self.data_sufficient,
            'assessment_method': self.assessment_method,
            'model_version': self.model_version,
            'assessed_at': self.assessed_at.isoformat() if self.assessed_at else None,
            'is_current': self.is_current,
        }


# ─── 14. Inspection Outcomes ──────────────────────────────────────────────────

class InspectionOutcome(db.Model):
    __tablename__ = 'inspection_outcomes'
    id = db.Column(ID_TYPE, primary_key=True, autoincrement=True)
    service_record_id = db.Column(db.BigInteger, db.ForeignKey('service_records.id', ondelete='CASCADE'),
                                   nullable=False)
    vehicle_id = db.Column(db.BigInteger, db.ForeignKey('vehicles.id', ondelete='CASCADE'),
                            nullable=False)
    component_id = db.Column(db.BigInteger, db.ForeignKey('components.id', ondelete='SET NULL'),
                              nullable=True)
    inspection_date = db.Column(db.Date, nullable=False)
    condition = db.Column(db.Enum('GOOD', 'FAIR', 'POOR', 'CRITICAL', 'REPLACED', name='condition_type'),
                           nullable=False)
    risk_level = db.Column(db.String(20), nullable=True)
    finding = db.Column(db.Text, nullable=True)
    action_taken = db.Column(db.Text, nullable=True)
    follow_up_required = db.Column(db.Boolean, default=False)
    follow_up_by = db.Column(db.Date, nullable=True)
    inspector = db.Column(db.String(150), nullable=True)
    is_synthetic = db.Column(db.Boolean, default=False, server_default=db.false(), nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    vehicle = db.relationship('Vehicle', backref='inspection_outcomes')
    component = db.relationship('Component', backref='inspection_outcomes')

    def to_dict(self):
        return {
            'id': self.id,
            'service_record_id': self.service_record_id,
            'vehicle_id': self.vehicle_id,
            'component_id': self.component_id,
            'component_name': self.component.name if self.component else None,
            'inspection_date': self.inspection_date.isoformat() if self.inspection_date else None,
            'condition': self.condition,
            'risk_level': self.risk_level,
            'finding': self.finding,
            'action_taken': self.action_taken,
            'follow_up_required': self.follow_up_required,
            'follow_up_by': self.follow_up_by.isoformat() if self.follow_up_by else None,
            'inspector': self.inspector,
            'is_synthetic': self.is_synthetic,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


# ─── 15. Suppliers ────────────────────────────────────────────────────────────

class Supplier(db.Model):
    __tablename__ = 'suppliers'
    id = db.Column(ID_TYPE, primary_key=True, autoincrement=True)
    name = db.Column(db.String(200), nullable=False)
    code = db.Column(db.String(30), unique=True, nullable=False)
    contact_person = db.Column(db.String(150), nullable=True)
    email = db.Column(db.String(120), nullable=True)
    phone = db.Column(db.String(20), nullable=True)
    address = db.Column(db.Text, nullable=True)
    city = db.Column(db.String(100), nullable=True)
    state = db.Column(db.String(100), nullable=True)
    gstin = db.Column(db.String(20), nullable=True)
    payment_terms = db.Column(db.String(100), nullable=True)
    lead_time_days = db.Column(db.Integer, default=7)
    rating = db.Column(db.Numeric(3, 1), nullable=True)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'code': self.code,
            'contact_person': self.contact_person,
            'email': self.email,
            'phone': self.phone,
            'city': self.city,
            'state': self.state,
            'payment_terms': self.payment_terms,
            'lead_time_days': self.lead_time_days,
            'rating': float(self.rating) if self.rating else None,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


# ─── 16. Part Inventory ───────────────────────────────────────────────────────

class PartInventory(db.Model):
    __tablename__ = 'part_inventory'
    id = db.Column(ID_TYPE, primary_key=True, autoincrement=True)
    spare_part_id = db.Column(db.BigInteger, db.ForeignKey('spare_parts.id', ondelete='CASCADE'),
                               nullable=False, index=True)
    service_center_id = db.Column(db.BigInteger, db.ForeignKey('service_centers.id', ondelete='CASCADE'),
                                   nullable=False)
    quantity = db.Column(db.Integer, default=0, nullable=False)
    reserved_quantity = db.Column(db.Integer, default=0)
    bin_location = db.Column(db.String(50), nullable=True)
    last_restocked = db.Column(db.DateTime, nullable=True)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    __table_args__ = (
        db.UniqueConstraint('spare_part_id', 'service_center_id', name='uq_part_location'),
        db.CheckConstraint('quantity >= 0', name='ck_quantity_positive'),
    )

    def to_dict(self):
        return {
            'id': self.id,
            'spare_part_id': self.spare_part_id,
            'part_name': self.spare_part.name if self.spare_part else None,
            'part_number': self.spare_part.part_number if self.spare_part else None,
            'service_center_id': self.service_center_id,
            'service_center_name': self.location.name if self.location else None,
            'quantity': self.quantity,
            'reserved_quantity': self.reserved_quantity,
            'bin_location': self.bin_location,
            'reorder_threshold': self.spare_part.reorder_threshold if self.spare_part else None,
            'is_low_stock': self.quantity <= (self.spare_part.reorder_threshold if self.spare_part else 5),
            'last_restocked': self.last_restocked.isoformat() if self.last_restocked else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


# ─── 17. Stock Movements ──────────────────────────────────────────────────────

class StockMovement(db.Model):
    __tablename__ = 'stock_movements'
    id = db.Column(ID_TYPE, primary_key=True, autoincrement=True)
    spare_part_id = db.Column(db.BigInteger, db.ForeignKey('spare_parts.id', ondelete='RESTRICT'),
                               nullable=False, index=True)
    service_center_id = db.Column(db.BigInteger, db.ForeignKey('service_centers.id', ondelete='RESTRICT'),
                                   nullable=False)
    movement_type = db.Column(db.Enum(
        'RECEIVED', 'ISSUED', 'RETURNED', 'DAMAGED', 'ADJUSTED', 'TRANSFERRED',
        name='movement_type'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    unit_cost = db.Column(db.Numeric(10, 2), nullable=True)
    reference_id = db.Column(db.BigInteger, nullable=True)  # service_record_id or po_id
    reference_type = db.Column(db.String(50), nullable=True)
    reason = db.Column(db.Text, nullable=True)
    performed_by = db.Column(db.String(150), nullable=True)
    batch_number = db.Column(db.String(50), nullable=True)
    movement_date = db.Column(db.DateTime, default=utcnow, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    service_center = db.relationship('ServiceCenter', backref='stock_movements')

    def to_dict(self):
        return {
            'id': self.id,
            'spare_part_id': self.spare_part_id,
            'part_name': self.spare_part.name if self.spare_part else None,
            'part_number': self.spare_part.part_number if self.spare_part else None,
            'service_center_id': self.service_center_id,
            'service_center_name': self.service_center.name if self.service_center else None,
            'movement_type': self.movement_type,
            'quantity': self.quantity,
            'unit_cost': float(self.unit_cost) if self.unit_cost else None,
            'reference_id': self.reference_id,
            'reference_type': self.reference_type,
            'reason': self.reason,
            'performed_by': self.performed_by,
            'movement_date': self.movement_date.isoformat() if self.movement_date else None,
        }


# ─── 18. Vehicle Documents ────────────────────────────────────────────────────

class VehicleDocument(db.Model):
    __tablename__ = 'vehicle_documents'
    id = db.Column(ID_TYPE, primary_key=True, autoincrement=True)
    vehicle_id = db.Column(db.BigInteger, db.ForeignKey('vehicles.id', ondelete='CASCADE'),
                            nullable=False, index=True)
    uploaded_by = db.Column(db.BigInteger, db.ForeignKey('users.id', ondelete='SET NULL'),
                             nullable=True)
    document_type = db.Column(db.Enum(
        'RC', 'INSURANCE', 'PUC', 'INVOICE', 'WARRANTY', 'INSPECTION',
        'ROAD_TAX', 'FITNESS', 'PERMIT', 'OTHER', name='doc_type'), nullable=False)
    original_filename = db.Column(db.String(300), nullable=False)
    storage_key = db.Column(db.String(500), nullable=False, unique=True)
    file_data = deferred(db.Column(db.LargeBinary, nullable=True))
    mime_type = db.Column(db.String(100), nullable=True)
    file_size = db.Column(db.Integer, nullable=True)
    expiry_date = db.Column(db.Date, nullable=True)
    document_number = db.Column(db.String(100), nullable=True)
    issuing_authority = db.Column(db.String(200), nullable=True)
    notes = db.Column(db.Text, nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    upload_date = db.Column(db.DateTime, default=utcnow, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'vehicle_id': self.vehicle_id,
            'vehicle_reg': self.vehicle.registration_number if self.vehicle else None,
            'uploaded_by': self.uploaded_by,
            'uploader_name': self.uploader.full_name if self.uploader else None,
            'document_type': self.document_type,
            'original_filename': self.original_filename,
            'storage_key': self.storage_key,
            'mime_type': self.mime_type,
            'file_size': self.file_size,
            'expiry_date': self.expiry_date.isoformat() if self.expiry_date else None,
            'document_number': self.document_number,
            'issuing_authority': self.issuing_authority,
            'notes': self.notes,
            'is_expired': self.expiry_date and self.expiry_date < datetime.now().date() if self.expiry_date else False,
            'upload_date': self.upload_date.isoformat() if self.upload_date else None,
        }


# ─── 19. Alerts ───────────────────────────────────────────────────────────────

class Alert(db.Model):
    __tablename__ = 'alerts'
    id = db.Column(ID_TYPE, primary_key=True, autoincrement=True)
    vehicle_id = db.Column(db.BigInteger, db.ForeignKey('vehicles.id', ondelete='CASCADE'),
                            nullable=True, index=True)
    alert_type = db.Column(db.Enum(
        'MAINTENANCE_DUE', 'MAINTENANCE_OVERDUE', 'HIGH_RISK_COMPONENT',
        'LOW_STOCK', 'DOCUMENT_EXPIRING', 'MECHANIC_OVERLOADED',
        'SYSTEM_ERROR', 'IMPORT_FAILED', 'CUSTOM', name='alert_type'), nullable=False)
    severity = db.Column(db.Enum('INFO', 'WARNING', 'CRITICAL', name='severity'),
                          default='WARNING', nullable=False)
    title = db.Column(db.String(300), nullable=False)
    message = db.Column(db.Text, nullable=False)
    related_entity_type = db.Column(db.String(50), nullable=True)
    related_entity_id = db.Column(db.BigInteger, nullable=True)
    action_url = db.Column(db.String(500), nullable=True)
    is_read = db.Column(db.Boolean, default=False)
    is_resolved = db.Column(db.Boolean, default=False)
    resolved_at = db.Column(db.DateTime, nullable=True)
    resolved_by = db.Column(db.BigInteger, db.ForeignKey('users.id', ondelete='SET NULL'),
                             nullable=True)
    dedup_key = db.Column(db.String(200), nullable=True, index=True)  # prevent duplicates
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'vehicle_id': self.vehicle_id,
            'vehicle_reg': self.vehicle.registration_number if self.vehicle else None,
            'alert_type': self.alert_type,
            'severity': self.severity,
            'title': self.title,
            'message': self.message,
            'related_entity_type': self.related_entity_type,
            'related_entity_id': self.related_entity_id,
            'action_url': self.action_url,
            'is_read': self.is_read,
            'is_resolved': self.is_resolved,
            'resolved_at': self.resolved_at.isoformat() if self.resolved_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


# ─── 20. Audit Logs ───────────────────────────────────────────────────────────

class AuditLog(db.Model):
    __tablename__ = 'audit_logs'
    id = db.Column(ID_TYPE, primary_key=True, autoincrement=True)
    user_id = db.Column(db.BigInteger, db.ForeignKey('users.id', ondelete='SET NULL'),
                         nullable=True, index=True)
    action = db.Column(db.String(100), nullable=False)
    entity_type = db.Column(db.String(50), nullable=True)
    entity_id = db.Column(db.BigInteger, nullable=True)
    old_values = db.Column(db.Text, nullable=True)   # JSON
    new_values = db.Column(db.Text, nullable=True)   # JSON
    description = db.Column(db.Text, nullable=True)
    ip_address = db.Column(db.String(45), nullable=True)
    user_agent = db.Column(db.String(500), nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    def to_dict(self):
        import json
        return {
            'id': self.id,
            'user_id': self.user_id,
            'user_name': self.acting_user.full_name if self.acting_user else 'System',
            'action': self.action,
            'entity_type': self.entity_type,
            'entity_id': self.entity_id,
            'description': self.description,
            'ip_address': self.ip_address,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


# ─── 21. Workload Summaries ───────────────────────────────────────────────────

class WorkloadSummary(db.Model):
    __tablename__ = 'workload_summaries'
    id = db.Column(ID_TYPE, primary_key=True, autoincrement=True)
    service_center_id = db.Column(db.BigInteger, db.ForeignKey('service_centers.id', ondelete='CASCADE'),
                                   nullable=False)
    mechanic_id = db.Column(db.BigInteger, db.ForeignKey('mechanics.id', ondelete='CASCADE'),
                             nullable=True)
    summary_date = db.Column(db.Date, nullable=False)
    total_jobs = db.Column(db.Integer, default=0)
    completed_jobs = db.Column(db.Integer, default=0)
    in_progress_jobs = db.Column(db.Integer, default=0)
    overdue_jobs = db.Column(db.Integer, default=0)
    total_hours = db.Column(db.Numeric(6, 1), default=0)
    utilization_pct = db.Column(db.Numeric(5, 2), nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    __table_args__ = (
        db.UniqueConstraint('service_center_id', 'mechanic_id', 'summary_date',
                            name='uq_workload_summary'),
    )

    service_center = db.relationship('ServiceCenter', backref='workload_summaries')
    mechanic = db.relationship('Mechanic', backref='workload_summaries')

    def to_dict(self):
        return {
            'id': self.id,
            'service_center_id': self.service_center_id,
            'service_center_name': self.service_center.name if self.service_center else None,
            'mechanic_id': self.mechanic_id,
            'mechanic_name': self.mechanic.name if self.mechanic else None,
            'summary_date': self.summary_date.isoformat() if self.summary_date else None,
            'total_jobs': self.total_jobs,
            'completed_jobs': self.completed_jobs,
            'in_progress_jobs': self.in_progress_jobs,
            'overdue_jobs': self.overdue_jobs,
            'total_hours': float(self.total_hours or 0),
            'utilization_pct': float(self.utilization_pct) if self.utilization_pct else None,
        }


class AssistantChatTurn(db.Model):
    __tablename__ = 'assistant_chat_turns'
    id = db.Column(ID_TYPE, primary_key=True, autoincrement=True)
    user_id = db.Column(db.BigInteger, db.ForeignKey('users.id', ondelete='CASCADE'),
                        nullable=False)
    vehicle_id = db.Column(db.BigInteger, db.ForeignKey('vehicles.id', ondelete='CASCADE'),
                           nullable=False)
    question = db.Column(db.Text, nullable=False)
    answer = db.Column(db.JSON, nullable=True)
    sources = db.Column(db.JSON, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    user = db.relationship('User', backref='assistant_chat_turns')
    vehicle = db.relationship('Vehicle', backref='assistant_chat_turns')

    __table_args__ = (
        db.Index('idx_assistant_chat_user_vehicle_created', 'user_id', 'vehicle_id', 'created_at'),
    )
