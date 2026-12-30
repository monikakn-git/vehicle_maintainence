"""Pytest fixtures for VEHIX test suite."""
import os
from datetime import date, datetime, timedelta
from decimal import Decimal

import pytest
from werkzeug.security import generate_password_hash

os.environ['FLASK_ENV'] = 'testing'
os.environ['USE_SQLITE'] = 'true'

from app import create_app
from app.extensions import db
from app.models import (
    Component, InspectionOutcome, Mechanic, Owner, PartInventory, ServiceCenter,
    ServiceRecord, SparePart, User, Vehicle,
)


@pytest.fixture(scope='session')
def app(tmp_path_factory):
    """Create an isolated test database with labeled inspection history."""
    app = create_app('testing')
    model_path = tmp_path_factory.mktemp('vehix-model') / 'failure_risk_model.joblib'
    upload_path = tmp_path_factory.mktemp('vehix-uploads')
    app.config.update({
        'TESTING': True,
        'RATELIMIT_ENABLED': False,
        'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
        'WTF_CSRF_ENABLED': False,
        'MODEL_ARTIFACT_PATH': str(model_path),
        'UPLOAD_FOLDER': str(upload_path),
    })

    with app.app_context():
        db.create_all()
        center = ServiceCenter(name='Test Service Center', code='TEST-01')
        db.session.add(center)
        db.session.flush()

        accounts = [
            ('admin', 'admin123', 'ADMIN'),
            ('fleet_mgr', 'fleet123', 'FLEET_MANAGER'),
            ('service_mgr', 'service123', 'SERVICE_MANAGER'),
            ('mechanic1', 'mech123', 'MECHANIC'),
            ('inv_mgr', 'inv123', 'INVENTORY_MANAGER'),
            ('owner1', 'owner123', 'VEHICLE_OWNER'),
        ]
        users = {}
        for username, password, role in accounts:
            user = User(
                username=username,
                email=f'{username}@example.test',
                password_hash=generate_password_hash(password),
                full_name=username.replace('_', ' ').title(),
                role=role,
            )
            db.session.add(user)
            users[username] = user
        db.session.flush()

        owner = Owner(
            user_id=users['owner1'].id,
            name='Test Vehicle Owner',
            email=users['owner1'].email,
        )
        other_owner = Owner(name='Other Test Owner')
        component = Component(
            name='Test Brakes',
            category='BRAKES',
            service_interval_km=30000,
            service_interval_days=365,
            criticality='HIGH',
            is_active=True,
        )
        part = SparePart(
            part_number='TEST-BRK-001',
            name='Test Brake Pad',
            category='BRAKES',
            unit_cost=Decimal('500.00'),
            reorder_threshold=5,
        )
        mechanic = Mechanic(
            employee_id='TEST-MECH-01',
            name='Test Mechanic',
            service_center_id=center.id,
        )
        db.session.add_all([owner, other_owner, component, part, mechanic])
        db.session.flush()

        db.session.add(PartInventory(
            spare_part_id=part.id,
            service_center_id=center.id,
            quantity=100,
        ))

        vehicles = []
        for index in range(10):
            vehicle = Vehicle(
                registration_number=f'TEST-{index + 1:03d}',
                vin=f'TESTVIN{index + 1:010d}',
                make='Test Motors',
                model=f'Model {index + 1}',
                year=2019 + index % 5,
                vehicle_type='TRUCK',
                fuel_type='DIESEL',
                transmission='MANUAL',
                owner_id=owner.id if index == 0 else other_owner.id,
                service_center_id=center.id,
                current_odometer=40000 + index * 1000,
            )
            db.session.add(vehicle)
            vehicles.append(vehicle)
        db.session.flush()

        # Test-only examples are manually labeled inspection records, not generated
        # model-training data used by the application or its production database.
        conditions = ('GOOD', 'POOR', 'FAIR', 'CRITICAL', 'GOOD')
        for vehicle_index, vehicle in enumerate(vehicles):
            for record_index, condition in enumerate(conditions):
                inspection_date = date.today() - timedelta(
                    days=100 - (vehicle_index * len(conditions) + record_index)
                )
                inspection_time = datetime.combine(inspection_date, datetime.min.time())
                odometer = vehicle.current_odometer - (len(conditions) - record_index) * 500
                service_record = ServiceRecord(
                    vehicle_id=vehicle.id,
                    service_center_id=center.id,
                    mechanic_id=mechanic.id,
                    service_type='INSPECTION',
                    start_date=inspection_time,
                    completion_date=inspection_time,
                    odometer_reading=odometer,
                    status='COMPLETED',
                )
                db.session.add(service_record)
                db.session.flush()
                db.session.add(InspectionOutcome(
                    service_record_id=service_record.id,
                    vehicle_id=vehicle.id,
                    component_id=component.id,
                    inspection_date=inspection_date,
                    condition=condition,
                    inspector='Test Mechanic',
                ))
        db.session.commit()

        yield app

        db.session.remove()
        db.drop_all()
        if model_path.exists():
            model_path.unlink()


@pytest.fixture
def client(app):
    """Flask test client."""
    return app.test_client()


@pytest.fixture
def auth_headers(client):
    """Obtain valid JWT auth headers as ADMIN."""
    res = client.post('/api/v1/auth/login', json={
        'username': 'admin',
        'password': 'admin123',
    })
    token = res.get_json()['access_token']
    return {'Authorization': f'Bearer {token}'}
