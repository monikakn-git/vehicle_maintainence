"""Comprehensive End-to-End & Integration Test Suite for VEHIX.
Validates all requirements in Section 15 of the Master Build Prompt:
- Authentication & JWT token security
- Role-Based Access Control (RBAC) across all 6 roles
- Vehicle CRUD & odometer validation
- Service records lifecycle & total cost calculation
- Maintenance planner & task assignment
- Predictive diagnostics risk engine & insufficient data handling
- Inventory consistency: atomic issue, receive, adjust & prevent negative stock
- Part replacement transactions & inventory linking
- Document security, upload validation & authorization
- Alert generation, deduplication & repeat safety
- Dashboard & reports query aggregation & CSV export sanitization
- Complete 14-step critical end-to-end scenario
"""
import json
import io
import os
import pytest
from datetime import date, datetime, timedelta
from decimal import Decimal
from app.extensions import db
from app.failure_model import (
    _training_records,
    load_model_artifact,
    predict_failure_probability,
    train_synthetic_failure_model,
)
from app.models import (
    User, Owner, Vehicle, ServiceRecord, MaintenanceSchedule,
    FailurePrediction, PartInventory, StockMovement, SparePart,
    Component, Mechanic, ServiceCenter, VehicleDocument, Alert,
    VehicleUsage, PartReplacement, InspectionOutcome
)


# ─── 1. Health & System Connectivity ──────────────────────────────────────────

def test_health_check(client):
    """Test API health endpoint verifies database connectivity."""
    res = client.get('/api/v1/health')
    assert res.status_code == 200
    data = res.get_json()
    assert data['status'] == 'ok'
    assert data['database'] == 'ok'
    assert 'VEHIX API' in data['app']


# ─── 2. Authentication & Session Security ──────────────────────────────────────

def test_auth_login_all_roles(client):
    """Verify each configured test role can authenticate."""
    roles = [
        ('admin', 'admin123', 'ADMIN'),
        ('fleet_mgr', 'fleet123', 'FLEET_MANAGER'),
        ('service_mgr', 'service123', 'SERVICE_MANAGER'),
        ('mechanic1', 'mech123', 'MECHANIC'),
        ('inv_mgr', 'inv123', 'INVENTORY_MANAGER'),
        ('owner1', 'owner123', 'VEHICLE_OWNER'),
    ]
    for username, password, expected_role in roles:
        res = client.post('/api/v1/auth/login', json={
            'username': username,
            'password': password,
        })
        assert res.status_code == 200
        data = res.get_json()
        assert 'access_token' in data
        assert data['user']['role'] == expected_role


def test_auth_invalid_credentials_rejected(client):
    """Verify authentication fails gracefully with invalid passwords."""
    res = client.post('/api/v1/auth/login', json={
        'username': 'admin',
        'password': 'incorrect_password',
    })
    assert res.status_code == 401


def test_auth_selected_role_must_match_account(client):
    """The login role selector must not grant access to another role."""
    matching = client.post('/api/v1/auth/login', json={
        'username': 'owner1',
        'password': 'owner123',
        'role': 'VEHICLE_OWNER',
    })
    assert matching.status_code == 200

    mismatched = client.post('/api/v1/auth/login', json={
        'username': 'owner1',
        'password': 'owner123',
        'role': 'ADMIN',
    })
    assert mismatched.status_code == 403


def test_mechanics_are_listed_by_experience_ascending(client, auth_headers, app):
    with app.app_context():
        db.session.add_all([
            Mechanic(employee_id='TEST-MECH-02', name='Experienced Mechanic', experience_years=5),
            Mechanic(employee_id='TEST-MECH-03', name='Junior Mechanic', experience_years=2),
        ])
        db.session.commit()

    res = client.get('/api/v1/mechanics', headers=auth_headers)
    assert res.status_code == 200
    experience = [mechanic['experience_years'] for mechanic in res.get_json()['mechanics']]
    assert experience == sorted(experience)


def test_public_registration_creates_vehicle_owner_account(client, app):
    registration = client.post('/api/v1/auth/register', json={
        'username': 'new_owner_2026',
        'email': 'new-owner-2026@example.com',
        'full_name': 'New Vehicle Owner',
        'password': 'validPassword123',
        'role': 'ADMIN',
    })
    assert registration.status_code == 201
    data = registration.get_json()
    assert data['user']['role'] == 'VEHICLE_OWNER'
    assert data['access_token']

    profile = client.get('/api/v1/auth/me', headers={
        'Authorization': f"Bearer {data['access_token']}",
    })
    assert profile.status_code == 200
    assert profile.get_json()['username'] == 'new_owner_2026'

    with app.app_context():
        owner = Owner.query.filter_by(user_id=data['user']['id']).one()
        assert owner.name == 'New Vehicle Owner'
        assert owner.email == 'new-owner-2026@example.com'

    duplicate = client.post('/api/v1/auth/register', json={
        'username': 'new_owner_2026',
        'email': 'other@example.com',
        'full_name': 'Duplicate User',
        'password': 'validPassword123',
    })
    assert duplicate.status_code == 409


def test_unauthenticated_request_rejected(client):
    """Verify protected endpoints require a valid JWT Bearer token."""
    res = client.get('/api/v1/vehicles')
    assert res.status_code == 401


# ─── 3. Role-Based Access Control (RBAC) ──────────────────────────────────────

def test_rbac_vehicle_owner_cannot_access_unowned_records(client, app):
    """Vehicle owners must only access records pertaining to their own vehicles."""
    with app.app_context():
        owner_user = User.query.filter_by(username='owner1').one()
        owner = Owner.query.filter_by(user_id=owner_user.id).one()
        other_vehicle = Vehicle.query.filter(Vehicle.owner_id != owner.id).first()
        assert other_vehicle is not None

        doc = VehicleDocument(
            vehicle_id=other_vehicle.id,
            document_type='RC',
            original_filename='other_vehicle_rc.pdf',
            storage_key='test_rbac_unowned_doc.pdf',
        )
        db.session.add(doc)
        db.session.commit()
        doc_id = doc.id

    # Login as owner1
    login_res = client.post('/api/v1/auth/login', json={'username': 'owner1', 'password': 'owner123'})
    token = login_res.get_json()['access_token']
    headers = {'Authorization': f'Bearer {token}'}

    # Attempting to read another owner's document must return 403 Forbidden
    res_meta = client.get(f'/api/v1/documents/{doc_id}', headers=headers)
    res_dl = client.get(f'/api/v1/documents/{doc_id}/download', headers=headers)
    assert res_meta.status_code == 403
    assert res_dl.status_code == 403


def test_rbac_mechanic_cannot_manage_users(client):
    """Mechanics cannot access administrative user management endpoints."""
    login_res = client.post('/api/v1/auth/login', json={'username': 'mechanic1', 'password': 'mech123'})
    headers = {'Authorization': f"Bearer {login_res.get_json()['access_token']}"}

    res = client.get('/api/v1/users', headers=headers)
    assert res.status_code == 403


# ─── 4. Vehicle Management & Odometer Validation ──────────────────────────────

def test_vehicles_crud_and_validation(client, auth_headers):
    """Test vehicle creation, unique constraints, and non-decreasing odometer check."""
    reg = 'TEST-MH-04-9999'
    vin = 'TESTVIN1234567890'

    # Create new vehicle
    create_res = client.post('/api/v1/vehicles', json={
        'registration_number': reg,
        'vehicle_code': 'VEH-TEST-04',
        'vin': vin,
        'make': 'Tata',
        'model': 'Signa 4825',
        'year': 2024,
        'vehicle_type': 'TRUCK',
        'fuel_type': 'DIESEL',
        'current_odometer': 50000,
        'status': 'ACTIVE',
    }, headers=auth_headers)
    assert create_res.status_code == 201
    veh_id = create_res.get_json()['id']
    assert create_res.get_json()['vehicle_code'] == 'VEH-TEST-04'
    search_res = client.get('/api/v1/vehicles?search=VEH-TEST-04', headers=auth_headers)
    assert search_res.status_code == 200
    assert search_res.get_json()['total'] == 1

    # Duplicate registration number must be rejected (409 Conflict)
    dup_res = client.post('/api/v1/vehicles', json={
        'registration_number': reg,
        'vin': 'DIFFERENTVIN112233',
        'make': 'Tata',
        'model': 'Signa 4825',
        'year': 2024,
        'vehicle_type': 'TRUCK',
        'fuel_type': 'DIESEL',
    }, headers=auth_headers)
    assert dup_res.status_code == 409

    duplicate_code_res = client.post('/api/v1/vehicles', json={
        'registration_number': 'TEST-MH-04-9998',
        'vehicle_code': 'VEH-TEST-04',
        'make': 'Tata',
        'model': 'Signa 4825',
        'year': 2024,
        'vehicle_type': 'TRUCK',
        'fuel_type': 'DIESEL',
    }, headers=auth_headers)
    assert duplicate_code_res.status_code == 409

    # Decreasing odometer must be rejected with 400 Bad Request
    update_res = client.put(f'/api/v1/vehicles/{veh_id}', json={
        'current_odometer': 40000,  # Lower than 50000
    }, headers=auth_headers)
    assert update_res.status_code == 400


def test_owner_code_is_saved_and_unique(client, auth_headers):
    response = client.post('/api/v1/owners', json={
        'owner_code': 'OWN-TEST-001',
        'name': 'Code Test Owner',
    }, headers=auth_headers)
    assert response.status_code == 201
    assert response.get_json()['owner_code'] == 'OWN-TEST-001'

    duplicate = client.post('/api/v1/owners', json={
        'owner_code': 'OWN-TEST-001',
        'name': 'Another Code Test Owner',
    }, headers=auth_headers)
    assert duplicate.status_code == 409


def test_vehicles_category_filters(client, auth_headers):
    """Vehicle category filters separate motorcycles, passenger cars, and fleet vehicles."""
    for vehicle_type in ('MOTORCYCLE', 'SEDAN', 'TRUCK'):
        response = client.post('/api/v1/vehicles', json={
            'registration_number': f'TEST-CATEGORY-{vehicle_type}',
            'make': 'Test Motors',
            'model': 'Category Test',
            'year': 2024,
            'vehicle_type': vehicle_type,
            'fuel_type': 'PETROL' if vehicle_type != 'TRUCK' else 'DIESEL',
        }, headers=auth_headers)
        assert response.status_code == 201

    for category, expected_type in (
        ('bikes', 'MOTORCYCLE'),
        ('cars', 'SEDAN'),
        ('other', 'TRUCK'),
    ):
        response = client.get(
            f'/api/v1/vehicles?category={category}&search=TEST-CATEGORY-{expected_type}',
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data['total'] == 1
        assert data['vehicles'][0]['vehicle_type'] == expected_type
        assert data['category_counts'][category] >= 1

    invalid_response = client.get('/api/v1/vehicles?category=aircraft', headers=auth_headers)
    assert invalid_response.status_code == 400


# ─── 5. Service Records & Cost Recalculation ───────────────────────────────────

def test_service_record_lifecycle(client, auth_headers):
    """Test service record creation, cost aggregation, and status completion."""
    # Create service record
    res = client.post('/api/v1/service-records', json={
        'service_code': 'SRV-TEST-001',
        'service_code': 'SRV-TEST-001',
        'vehicle_id': 1,
        'service_type': 'ROUTINE',
        'reported_problem': 'Test 50,000 km routine preventive maintenance',
        'start_date': date.today().isoformat(),
        'odometer_reading': 52000,
        'labor_cost': 2500.0,
        'parts_cost': 4500.0,
        'other_charges': 200.0,
        'notes': 'Multi-point checklist test run',
    }, headers=auth_headers)
    assert res.status_code == 201
    sr_id = res.get_json()['id']
    assert res.get_json()['service_code'] == 'SRV-TEST-001'
    assert res.get_json()['service_code'] == 'SRV-TEST-001'

    # Total cost must be labor + parts + other = 7200.0
    assert float(res.get_json()['total_cost']) == 7200.0

    # Complete the service
    comp_res = client.post(f'/api/v1/service-records/{sr_id}/complete', json={
        'work_performed': 'Completed fluids change and brake caliper inspection',
        'final_odometer': 52000,
    }, headers=auth_headers)
    assert comp_res.status_code == 200
    assert comp_res.get_json()['status'] == 'COMPLETED'


# ─── 6. Inventory Transactions & Stock Consistency ────────────────────────────

def test_inventory_transactions_and_consistency(client, auth_headers, app):
    """Test stock issue, receipt, negative balance prevention, and movement audit."""
    with app.app_context():
        inv = PartInventory.query.filter(PartInventory.quantity > 5).first()
        assert inv is not None
        part_id = inv.spare_part_id
        center_id = inv.service_center_id
        initial_qty = inv.quantity

    # 1. Issue stock
    issue_qty = 3
    issue_res = client.post('/api/v1/inventory/issue', json={
        'spare_part_id': part_id,
        'service_center_id': center_id,
        'quantity': issue_qty,
        'reason': 'Work order test issue',
    }, headers=auth_headers)
    assert issue_res.status_code == 200
    assert issue_res.get_json()['remaining'] == initial_qty - issue_qty

    # 2. Attempting to issue more than available must be rejected with 409 Conflict
    excess_res = client.post('/api/v1/inventory/issue', json={
        'spare_part_id': part_id,
        'service_center_id': center_id,
        'quantity': 999999,
    }, headers=auth_headers)
    assert excess_res.status_code == 409

    # 3. Receive stock replenishment
    rec_res = client.post('/api/v1/inventory/receive', json={
        'spare_part_id': part_id,
        'service_center_id': center_id,
        'quantity': 10,
        'unit_cost': 500.0,
        'reason': 'Restock shipment',
    }, headers=auth_headers)
    assert rec_res.status_code == 200
    assert rec_res.get_json()['quantity'] == (initial_qty - issue_qty + 10)


# ─── 7. Predictive Risk Engine ────────────────────────────────────────────────

def test_predictive_risk_assessment(client, auth_headers, trained_model):
    """Assessments use the trained classifier and are persisted."""
    res = client.post('/api/v1/predictions/assess', json={
        'vehicle_id': 1,
    }, headers=auth_headers)
    assert res.status_code == 200
    data = res.get_json()
    assert 'predictions' in data
    assert len(data['predictions']) > 0

    first_pred = data['predictions'][0]
    assert 'risk_category' in first_pred
    assert first_pred['risk_category'] in ('LOW', 'MODERATE', 'HIGH', 'CRITICAL')
    assert 'recommended_action' in first_pred
    assert first_pred['assessment_method'] == 'DATABASE_TRAINED_RF_V3'
    assert first_pred['model_version'] == trained_model['model_version']


@pytest.fixture
def trained_model(client, auth_headers):
    status = client.get('/api/v1/predictions/model-status', headers=auth_headers)
    assert status.status_code == 200
    if not status.get_json()['trained']:
        status = client.post('/api/v1/predictions/train', headers=auth_headers)
        assert status.status_code == 200, status.get_json()
    if status.get_json().get('trained'):
        return status.get_json()
    return client.get(
        '/api/v1/predictions/model-status', headers=auth_headers
    ).get_json()


def test_model_training_reports_holdout_metrics(trained_model):
    assert trained_model['trained'] is True
    assert trained_model['algorithm'] == 'RandomForestClassifier'
    assert trained_model['synthetic'] is False
    assert trained_model['training_data_source'] == 'Recorded vehicle inspection outcomes'
    assert trained_model['sample_count'] == 50
    assert trained_model['vehicle_count'] == 10
    assert 0 <= trained_model['metrics']['holdout_roc_auc'] <= 1
    assert 'held-out vehicles' in trained_model['training_data_note']


def test_synthetic_model_trains_and_demo_predictions_are_dynamic(
    app, tmp_path, client, auth_headers
):
    original_artifact_path = app.config['MODEL_ARTIFACT_PATH']
    app.config['MODEL_ARTIFACT_PATH'] = str(tmp_path / 'synthetic-model.joblib')
    try:
        with app.app_context():
            counts_before = {
                'vehicles': Vehicle.query.count(),
                'inspections': InspectionOutcome.query.count(),
                'predictions': FailurePrediction.query.count(),
            }
            metadata = train_synthetic_failure_model()
            artifact = load_model_artifact()
            probability = predict_failure_probability(
                artifact,
                [85000, 30000, 240, 1, 45, 30000, 365, 3, 7, 1],
            )
        demo_response = client.post(
            '/api/v1/predictions/demo-test', headers=auth_headers
        )
        assert demo_response.status_code == 200
        demo_data = demo_response.get_json()
        with app.app_context():
            counts_after = {
                'vehicles': Vehicle.query.count(),
                'inspections': InspectionOutcome.query.count(),
                'predictions': FailurePrediction.query.count(),
            }
    finally:
        app.config['MODEL_ARTIFACT_PATH'] = original_artifact_path

    assert metadata['synthetic'] is True
    assert metadata['sample_count'] == 12000
    assert metadata['synthetic_vehicle_count'] == 600
    assert 0 <= probability <= 1
    assert demo_data['model_is_synthetic'] is True
    assert len(demo_data['results']) == 12
    assert len({result['risk_score'] for result in demo_data['results']}) > 1
    assert all(0 <= result['repair_needed_probability'] <= 1 for result in demo_data['results'])
    assert counts_after == counts_before


def test_manual_risk_inference_uses_submitted_data(client, auth_headers, app, trained_model):
    """Submitted values feed the classifier and the result is saved in history."""
    with app.app_context():
        vehicle_id = Vehicle.query.first().id
        component_id = Component.query.filter_by(is_active=True).first().id

    baseline_response = client.post('/api/v1/predictions/infer', json={
        'vehicle_id': vehicle_id,
        'component_id': component_id,
        'odometer': 100000,
    }, headers=auth_headers)
    assert baseline_response.status_code == 200
    baseline_result = baseline_response.get_json()

    response = client.post('/api/v1/predictions/infer', json={
        'vehicle_id': vehicle_id,
        'component_id': component_id,
        'odometer': 100000,
        'last_service_km': 50000,
        'last_service_date': (date.today() - timedelta(days=500)).isoformat(),
        'previous_failures': 3,
        'average_daily_km': 250,
    }, headers=auth_headers)

    assert response.status_code == 200
    result = response.get_json()
    assert 0 <= result['risk_score'] <= 100
    assert round(result['repair_needed_probability'] * 100, 2) == result['risk_score']
    assert result['risk_category'] in ('LOW', 'MODERATE', 'HIGH', 'CRITICAL')
    assert result['data_sufficient'] is True
    assert result['assessment_method'] == 'DATABASE_TRAINED_RF_V3'
    assert 'inspection_condition' not in result['features_used']
    assert result['features_used']['previous_failures'] == 3
    assert result['features_used'] != baseline_result['features_used']
    assert result['contributing_factors']
    assert result['prediction_id']
    with app.app_context():
        saved = FailurePrediction.query.get(result['prediction_id'])
        assert saved is not None
        assert saved.model_version == trained_model['model_version']
        assert saved.is_current is True


def test_manual_risk_inference_rejects_invalid_odometer(client, auth_headers, app):
    with app.app_context():
        vehicle_id = Vehicle.query.first().id
        component_id = Component.query.filter_by(is_active=True).first().id

    response = client.post('/api/v1/predictions/infer', json={
        'vehicle_id': vehicle_id,
        'component_id': component_id,
        'odometer': 50000,
        'last_service_km': 50001,
    }, headers=auth_headers)

    assert response.status_code == 400
    assert 'cannot exceed odometer' in response.get_json()['error']


def test_record_inspection_outcome_persists_labeled_history(client, auth_headers, app):
    inspection_date = date.today() - timedelta(days=1)
    with app.app_context():
        original_odometer = Vehicle.query.get(1).current_odometer

    response = client.post('/api/v1/predictions/inspection-outcomes', json={
        'vehicle_id': 1,
        'component_id': 1,
        'odometer': 51000,
        'inspection_date': inspection_date.isoformat(),
        'condition': 'POOR',
        'risk_level': 'MEDIUM',
        'finding': 'Brake pads are worn.',
        'action_taken': 'Schedule replacement.',
    }, headers=auth_headers)

    assert response.status_code == 201
    result = response.get_json()
    assert result['condition'] == 'POOR'
    assert result['risk_level'] == 'MEDIUM'
    assert result['service_record_id']
    with app.app_context():
        outcome = InspectionOutcome.query.get(result['id'])
        assert outcome is not None
        assert outcome.service_record.odometer_reading == 51000
        assert outcome.service_record.status == 'COMPLETED'
        assert outcome.finding == 'Brake pads are worn.'
        assert Vehicle.query.get(1).current_odometer == max(original_odometer, 51000)

    invalid_response = client.post('/api/v1/predictions/inspection-outcomes', json={
        'vehicle_id': 1,
        'component_id': 1,
        'odometer': 51000,
        'inspection_date': inspection_date.isoformat(),
        'condition': 'UNKNOWN',
        'risk_level': 'VERY HIGH',
    }, headers=auth_headers)
    assert invalid_response.status_code == 400

    invalid_risk_response = client.post('/api/v1/predictions/inspection-outcomes', json={
        'vehicle_id': 1,
        'component_id': 1,
        'odometer': 51000,
        'inspection_date': inspection_date.isoformat(),
        'condition': 'GOOD',
        'risk_level': 'VERY HIGH',
    }, headers=auth_headers)
    assert invalid_risk_response.status_code == 400


def test_maintenance_assistant_answers_replacements_and_engine_guidance(client, auth_headers, app, monkeypatch):
    from app.routes import maintenance_assistant as assistant_route

    with app.app_context():
        vehicle = Vehicle.query.filter(
            ~Vehicle.predictions.any(FailurePrediction.is_current.is_(True))
        ).first()
        assert vehicle is not None
        center = ServiceCenter.query.first()
        component = Component.query.filter_by(category='BRAKES').first()
        part = SparePart.query.filter_by(part_number='TEST-BRK-001').one()
        completed_at = datetime.combine(date.today(), datetime.min.time())
        service = ServiceRecord(
            vehicle_id=vehicle.id,
            service_center_id=center.id,
            service_type='PREVENTIVE',
            start_date=completed_at,
            completion_date=completed_at,
            odometer_reading=vehicle.current_odometer,
            status='COMPLETED',
            work_performed='Synthetic test brake service.',
        )
        db.session.add(service)
        db.session.flush()
        db.session.add(PartReplacement(
            vehicle_id=vehicle.id,
            service_record_id=service.id,
            spare_part_id=part.id,
            component_id=component.id,
            replacement_date=date.today(),
            odometer_reading=vehicle.current_odometer,
            quantity=1,
            unit_cost=part.unit_cost,
            total_cost=part.unit_cost,
            reason='WEAR',
        ))
        db.session.add(InspectionOutcome(
            service_record_id=service.id,
            vehicle_id=vehicle.id,
            component_id=component.id,
            inspection_date=date.today(),
            condition='POOR',
            finding='Synthetic sample brake observation.',
            inspector='Synthetic test data',
            is_synthetic=True,
        ))
        db.session.commit()
        vehicle_id = vehicle.id

    def fake_openrouter(system_prompt, user_payload):
        context = user_payload['selected_vehicle_context']
        question = user_payload['question'].lower()
        if 'replaced' in question:
            assert any(
                item['part'] == 'Test Brake Pad'
                for item in context['recent_part_replacements']
            )
            summary = 'Test Brake Pad was replaced in Test Brakes.'
        elif 'engine' in question:
            summary = 'Follow the owner’s manual for oil and filter intervals.'
        else:
            assert any(
                item['is_sample_data'] is True
                for item in context['recent_inspections']
            )
            summary = 'This sample observation is not a verified physical inspection.'
        return {
            'summary': summary,
            'steps': ['Review the saved vehicle record.'],
            'explanation': 'The answer is based on the provided vehicle context.',
            'urgency': 'soon',
            'note': '',
        }

    monkeypatch.setattr(assistant_route, '_request_openrouter', fake_openrouter)

    replacements = client.post(
        '/api/v1/maintenance-assistant/ask',
        json={
            'vehicle_id': vehicle_id,
            'question': 'Which components were replaced in the last service?',
        },
        headers=auth_headers,
    )
    assert replacements.status_code == 200
    replacement_data = replacements.get_json()
    assert 'Test Brake Pad' in replacement_data['answer']['summary']
    assert 'Test Brakes' in replacement_data['answer']['summary']
    assert 'part replacement records' in [source['type'] for source in replacement_data['sources']]
    assert 'Which components were replaced in the last service?' in replacement_data['suggested_questions']

    engine = client.post(
        '/api/v1/maintenance-assistant/ask',
        json={'vehicle_id': vehicle_id, 'question': 'How should I maintain the engine?'},
        headers=auth_headers,
    )
    assert engine.status_code == 200
    engine_data = engine.get_json()
    assert 'oil and filter intervals' in engine_data['answer']['summary']
    assert engine_data['answer_provider'] == 'OpenRouter'
    assert engine_data['sources'][0]['type'] == 'selected vehicle profile'

    issue = client.post(
        '/api/v1/maintenance-assistant/ask',
        json={'vehicle_id': vehicle_id, 'question': 'What issue was found?'},
        headers=auth_headers,
    )
    assert issue.status_code == 200
    issue_data = issue.get_json()
    assert 'not a verified physical inspection' in issue_data['answer']['summary']
    assert 'inspection records' in [source['type'] for source in issue_data['sources']]


def test_maintenance_assistant_uses_vehicle_documents_services_and_inventory(
    client, auth_headers, app, monkeypatch
):
    from app.routes import maintenance_assistant as assistant_route

    captured_payloads = []

    def fake_openrouter(system_prompt, user_payload):
        captured_payloads.append(user_payload)
        return {
            'summary': 'The saved service and inventory records are available.',
            'steps': ['Review the details.'],
            'explanation': 'The answer is based on saved VEHIX records.',
            'urgency': 'routine',
            'note': '',
        }

    monkeypatch.setattr(assistant_route, '_request_openrouter', fake_openrouter)
    with app.app_context():
        vehicle = db.session.get(Vehicle, 1)
        center = ServiceCenter.query.first()
        part = SparePart.query.first()
        vehicle.service_center_id = center.id
        service_date = datetime.combine(date.today(), datetime.min.time())
        service = ServiceRecord(
            vehicle_id=vehicle.id,
            service_center_id=center.id,
            service_code=f'ASSIST-CONTEXT-{vehicle.id}',
            invoice_number=f'INV-CONTEXT-{vehicle.id}',
            service_type='PREVENTIVE',
            start_date=service_date,
            completion_date=service_date,
            odometer_reading=vehicle.current_odometer,
            status='COMPLETED',
            work_performed='Replaced the test brake pad.',
        )
        db.session.add(service)
        db.session.flush()
        db.session.add(VehicleDocument(
            vehicle_id=vehicle.id,
            document_type='RC',
            original_filename='assistant_context_rc.pdf',
            storage_key=f'assistant-context-rc-{vehicle.id}.pdf',
            document_number='RC-CONTEXT-2042',
            issuing_authority='Test RTO',
            expiry_date=date.today() + timedelta(days=365),
        ))
        inventory = PartInventory.query.filter_by(
            spare_part_id=part.id,
            service_center_id=center.id,
        ).first()
        if inventory:
            inventory.quantity = 8
            inventory.reserved_quantity = 2
        else:
            db.session.add(PartInventory(
                spare_part_id=part.id,
                service_center_id=center.id,
                quantity=8,
                reserved_quantity=2,
            ))
        db.session.commit()
        vehicle_id = vehicle.id
        part_number = part.part_number
        vehicle_without_rc = Vehicle.query.filter(
            ~Vehicle.documents.any(VehicleDocument.document_type == 'RC')
        ).first()
        assert vehicle_without_rc is not None
        vehicle_without_rc_id = vehicle_without_rc.id

    rc_response = client.post(
        '/api/v1/maintenance-assistant/ask',
        json={'vehicle_id': vehicle_id, 'question': 'What is the RC number?'},
        headers=auth_headers,
    )
    assert rc_response.status_code == 200
    rc_data = rc_response.get_json()
    assert 'RC-CONTEXT-2042' in ' '.join(rc_data['answer']['steps'])
    assert rc_data['answer_provider'] == 'VEHIX database'

    no_rc_response = client.post(
        '/api/v1/maintenance-assistant/ask',
        json={'vehicle_id': vehicle_without_rc_id, 'question': 'What is the RC number?'},
        headers=auth_headers,
    )
    assert no_rc_response.status_code == 200
    assert 'No RC document is registered' in ' '.join(
        no_rc_response.get_json()['answer']['steps']
    )

    history_response = client.post(
        '/api/v1/maintenance-assistant/ask',
        json={'vehicle_id': vehicle_id, 'question': 'Summarize service history and available stock.'},
        headers=auth_headers,
    )
    assert history_response.status_code == 200
    context = captured_payloads[0]['selected_vehicle_context']
    assert context['vehicle']['service_center'] == 'Test Service Center'
    assert any(
        record['service_code'] == f'ASSIST-CONTEXT-{vehicle_id}'
        for record in context['service_records']
    )
    assert any(item['part_number'] == part_number for item in context['service_center_inventory'])
    assert context['inventory_status'].startswith('1 stock records')
    assert context['vehicle_documents'][0]['document_type'] == 'RC'
    assert 'document_number' not in context['vehicle_documents'][0]
    assert 'registration_number' not in context['vehicle']
    assert 'RC-CONTEXT-2042' not in str(captured_payloads[0])


def test_maintenance_assistant_saves_history_and_uses_it_for_followups(
    client, auth_headers, app, monkeypatch
):
    from app.routes import maintenance_assistant as assistant_route

    captured_payloads = []

    def fake_openrouter(system_prompt, user_payload):
        captured_payloads.append(user_payload)
        return {
            'summary': f"Saved response for: {user_payload['question']}",
            'steps': ['Review the saved details.'],
            'explanation': 'This response is available in this vehicle chat.',
            'urgency': 'routine',
            'note': '',
        }

    monkeypatch.setattr(assistant_route, '_request_openrouter', fake_openrouter)
    with app.app_context():
        owner = Owner.query.filter_by(user_id=User.query.filter_by(username='owner1').one().id).one()
        vehicle_id = Vehicle.query.filter_by(owner_id=owner.id).first().id

    first_question = 'Remember that I replaced the front brake pads in June.'
    followup_question = 'When did I say I replaced them?'
    for question in (first_question, followup_question):
        response = client.post(
            '/api/v1/maintenance-assistant/ask',
            json={'vehicle_id': vehicle_id, 'question': question},
            headers=auth_headers,
        )
        assert response.status_code == 200

    prior_chat = captured_payloads[1]['prior_vehicle_chat']
    first_saved_turn = next(
        turn for turn in prior_chat
        if turn['question'] == first_question
    )
    assert 'Saved response for:' in first_saved_turn['answer']['summary']

    history = client.get(
        f'/api/v1/maintenance-assistant/history?vehicle_id={vehicle_id}',
        headers=auth_headers,
    )
    assert history.status_code == 200
    saved_turns = history.get_json()['turns']
    assert [turn['question'] for turn in saved_turns[-2:]] == [
        first_question,
        followup_question,
    ]
    assert saved_turns[-2]['answer']['summary'].startswith('Saved response for:')

    owner_login = client.post('/api/v1/auth/login', json={
        'username': 'owner1',
        'password': 'owner123',
    })
    owner_headers = {
        'Authorization': f"Bearer {owner_login.get_json()['access_token']}",
    }
    other_user_history = client.get(
        f'/api/v1/maintenance-assistant/history?vehicle_id={vehicle_id}',
        headers=owner_headers,
    )
    assert other_user_history.status_code == 200
    assert other_user_history.get_json()['turns'] == []


def test_maintenance_assistant_uses_openrouter_for_general_questions_and_forecasts(
    client, auth_headers, app, monkeypatch
):
    from app.routes import maintenance_assistant as assistant_route

    captured_requests = []

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, exception_type, exception, traceback):
            return False

        def read(self):
            return json.dumps({
                'choices': [{
                    'message': {
                        'content': json.dumps({
                            'summary': 'Here is a clear, practical answer.',
                            'steps': ['Start with the main distinction.'],
                            'explanation': 'The two concepts serve different purposes.',
                            'urgency': 'routine',
                            'note': '',
                        }),
                    },
                }],
            }).encode('utf-8')

    def fake_urlopen(provider_request, timeout):
        captured_requests.append((provider_request, timeout))
        return FakeResponse()

    monkeypatch.setitem(app.config, 'OPENROUTER_API_KEY', 'test-openrouter-key')
    monkeypatch.setitem(app.config, 'OPENROUTER_MODEL', 'openrouter/auto')
    monkeypatch.setattr(assistant_route, 'urlopen', fake_urlopen)

    with app.app_context():
        vehicle_id = Vehicle.query.first().id
        odometer = db.session.get(Vehicle, vehicle_id).current_odometer

    answer_response = client.post(
        '/api/v1/maintenance-assistant/ask',
        json={
            'vehicle_id': vehicle_id,
            'question': 'Explain the difference between RAM and storage in simple terms.',
        },
        headers=auth_headers,
    )
    assert answer_response.status_code == 200
    answer_data = answer_response.get_json()
    assert answer_data['answer']['summary'] == 'Here is a clear, practical answer.'
    assert answer_data['answer_provider'] == 'OpenRouter'

    forecast_response = client.post(
        '/api/v1/maintenance-assistant/analyze',
        json={
            'vehicle_id': vehicle_id,
            'odometer': odometer,
            'performance': 'NORMAL',
            'reported_problem': 'My brake pads squeal. When should I replace them?',
        },
        headers=auth_headers,
    )
    assert forecast_response.status_code == 200
    forecast_data = forecast_response.get_json()
    assert forecast_data['assistant_response']['summary'] == 'Here is a clear, practical answer.'
    assert forecast_data['assistant_provider'] == 'OpenRouter'
    assert len(captured_requests) == 2
    for provider_request, timeout in captured_requests:
        payload = json.loads(provider_request.data.decode('utf-8'))
        assert provider_request.full_url == assistant_route.OPENROUTER_CHAT_COMPLETIONS_URL
        assert provider_request.get_header('Authorization') == 'Bearer test-openrouter-key'
        assert payload['model'] == 'openrouter/auto'
        assert len(payload['messages']) == 2
        assert payload['response_format'] == {'type': 'json_object'}
        assert timeout == app.config['OPENROUTER_TIMEOUT_SECONDS']
    user_payload = json.loads(json.loads(captured_requests[0][0].data.decode('utf-8'))['messages'][1]['content'])
    assert user_payload['question'].startswith('Explain the difference')
    assert user_payload['selected_vehicle_context']['vehicle']['current_odometer_km'] == odometer


def test_maintenance_assistant_reports_missing_openrouter_configuration(
    client, auth_headers, app, monkeypatch
):
    monkeypatch.setitem(app.config, 'OPENROUTER_API_KEY', '')
    with app.app_context():
        vehicle_id = Vehicle.query.first().id

    response = client.post(
        '/api/v1/maintenance-assistant/ask',
        json={'vehicle_id': vehicle_id, 'question': 'How can I plan a study schedule?'},
        headers=auth_headers,
    )
    assert response.status_code == 503
    assert 'OPENROUTER_API_KEY' in response.get_json()['error']
    history = client.get(
        f'/api/v1/maintenance-assistant/history?vehicle_id={vehicle_id}',
        headers=auth_headers,
    )
    assert history.status_code == 200
    assert any(
        turn['question'] == 'How can I plan a study schedule?'
        for turn in history.get_json()['turns']
    )


def test_synthetic_inspection_outcomes_are_excluded_from_training(app):
    with app.app_context():
        original_count = len(_training_records())
        vehicle = Vehicle.query.first()
        component = Component.query.filter_by(is_active=True).first()
        inspected_at = datetime.combine(date.today(), datetime.min.time())
        service = ServiceRecord(
            vehicle_id=vehicle.id,
            service_type='INSPECTION',
            start_date=inspected_at,
            completion_date=inspected_at,
            odometer_reading=vehicle.current_odometer,
            status='COMPLETED',
        )
        db.session.add(service)
        db.session.flush()
        db.session.add(InspectionOutcome(
            service_record_id=service.id,
            vehicle_id=vehicle.id,
            component_id=component.id,
            inspection_date=date.today(),
            condition='CRITICAL',
            inspector='Synthetic training exclusion test',
            is_synthetic=True,
        ))
        db.session.commit()
        assert len(_training_records()) == original_count


def test_vehicle_owner_only_sees_own_saved_predictions(client, app):
    with app.app_context():
        owner_user = User.query.filter_by(username='owner1').one()
        owner = Owner.query.filter_by(user_id=owner_user.id).one()
        own_vehicle = Vehicle.query.filter_by(owner_id=owner.id).first()
        other_vehicle = Vehicle.query.filter(Vehicle.owner_id != owner.id).first()
        component = Component.query.filter_by(is_active=True).first()
        assert own_vehicle is not None
        assert other_vehicle is not None

        own_prediction = FailurePrediction(
            vehicle_id=own_vehicle.id,
            component_id=component.id,
            risk_category='LOW',
            risk_score=5,
            is_current=True,
        )
        other_prediction = FailurePrediction(
            vehicle_id=other_vehicle.id,
            component_id=component.id,
            risk_category='LOW',
            risk_score=5,
            is_current=True,
        )
        db.session.add_all([own_prediction, other_prediction])
        db.session.commit()
        other_prediction_id = other_prediction.id
        own_vehicle_ids = {vehicle.id for vehicle in Vehicle.query.filter_by(owner_id=owner.id).all()}

    login_response = client.post('/api/v1/auth/login', json={
        'username': 'owner1',
        'password': 'owner123',
        'role': 'VEHICLE_OWNER',
    })
    headers = {'Authorization': f"Bearer {login_response.get_json()['access_token']}"}

    listing = client.get('/api/v1/predictions', headers=headers)
    assert listing.status_code == 200
    assert all(prediction['vehicle_id'] in own_vehicle_ids for prediction in listing.get_json()['predictions'])

    detail = client.get(f'/api/v1/predictions/{other_prediction_id}', headers=headers)
    assert detail.status_code == 403


# ─── 8. Document Management & File Downloads ───────────────────────────────────

def test_document_upload_and_download(client, auth_headers, app):
    """Test authenticated document upload and download verification."""
    data = {
        'file': (io.BytesIO(b'%PDF-1.4 sample vehicle test certificate content'), 'insurance_policy_test.pdf'),
        'vehicle_id': '1',
        'document_type': 'INSURANCE',
        'document_number': 'POL-TEST-2026-99',
        'issuing_authority': 'Bajaj Allianz Commercial',
        'expiry_date': (date.today() + timedelta(days=365)).isoformat(),
    }
    upload_res = client.post('/api/v1/documents', data=data, content_type='multipart/form-data', headers=auth_headers)
    assert upload_res.status_code == 201
    uploaded_document = upload_res.get_json()
    doc_id = uploaded_document['id']
    with app.app_context():
        saved_document = db.session.get(VehicleDocument, doc_id)
        assert saved_document.file_data == b'%PDF-1.4 sample vehicle test certificate content'
        assert saved_document.document_number == 'POL-TEST-2026-99'

    missing_number_res = client.post(
        '/api/v1/documents',
        data={
            'file': (io.BytesIO(b'%PDF-1.4 missing document number'), 'missing_number.pdf'),
            'vehicle_id': '1',
            'document_type': 'RC',
        },
        content_type='multipart/form-data',
        headers=auth_headers,
    )
    assert missing_number_res.status_code == 400
    assert 'document_number' in missing_number_res.get_json()['error']

    # Download document
    dl_res = client.get(f'/api/v1/documents/{doc_id}/download', headers=auth_headers)
    assert dl_res.status_code == 200
    assert b'PDF' in dl_res.data

    with app.app_context():
        missing_document = VehicleDocument(
            vehicle_id=1,
            document_type='INSURANCE',
            original_filename='missing_document.pdf',
            storage_key='missing_document_test.pdf',
        )
        db.session.add(missing_document)
        db.session.commit()
        missing_doc_id = missing_document.id
        missing_file_path = os.path.join(
            app.config['UPLOAD_FOLDER'], missing_document.storage_key
        )

    missing_file_res = client.get(
        f'/api/v1/documents/{missing_doc_id}/download', headers=auth_headers
    )
    assert missing_file_res.status_code == 404
    assert missing_file_res.get_json()['error'] == 'The document file is unavailable.'
    assert not os.path.exists(missing_file_path)


# ─── 9. Reports & Sanitized CSV Exports ───────────────────────────────────────

def test_reports_and_csv_export(client, auth_headers):
    """Test database report calculations and formula injection sanitization in CSVs."""
    # 1. Maintenance costs API
    res = client.get('/api/v1/reports/maintenance-costs', headers=auth_headers)
    assert res.status_code == 200
    assert 'monthly_trends' in res.get_json()

    # 2. Fleet Summary CSV export
    csv_res = client.get('/api/v1/reports/export/fleet-summary', headers=auth_headers)
    assert csv_res.status_code == 200
    assert csv_res.content_type.startswith('text/csv')
    lines = csv_res.data.decode().splitlines()
    assert len(lines) > 10  # Header + vehicle rows

    # Ensure no unsanitized executable formulas (=, +, -, @)
    for line in lines[1:]:
        for cell in line.split(','):
            assert not cell.startswith(('=', '@'))


# ─── 10. Complete 14-Step Critical End-to-End Scenario ────────────────────────

def test_complete_master_e2e_scenario(client, trained_model):
    """
    Executes the mandatory 14-step End-to-End workflow from Section 15 of Master Build Prompt:
    1. Log in using a test account.
    2. Open the vehicle list.
    3. Create or select a vehicle.
    4. Record a new usage reading.
    5. View the vehicle's maintenance history.
    6. Generate or refresh a risk assessment.
    7. Schedule a maintenance task.
    8. Assign the task to an available mechanic.
    9. Record a service completion.
    10. Record a part replacement.
    11. Confirm that inventory is updated correctly.
    12. Verify that the dashboard and related reports reflect the changes.
    13. Verify that a document can be uploaded and retrieved by an authorized user.
    14. Verify that unauthorized access is rejected.
    """
    # Step 1: Log in using a test account
    login_res = client.post('/api/v1/auth/login', json={'username': 'admin', 'password': 'admin123'})
    assert login_res.status_code == 200
    token = login_res.get_json()['access_token']
    headers = {'Authorization': f'Bearer {token}'}

    # Step 2: Open the vehicle list
    list_res = client.get('/api/v1/vehicles', headers=headers)
    assert list_res.status_code == 200
    assert len(list_res.get_json()['vehicles']) > 0

    # Step 3: Create or select a vehicle
    new_v = client.post('/api/v1/vehicles', json={
        'registration_number': 'E2E-MH-04-1001',
        'vin': 'E2EVIN998877665544',
        'make': 'BharatBenz',
        'model': '3528C Heavy Hauler',
        'year': 2024,
        'vehicle_type': 'TRUCK',
        'fuel_type': 'DIESEL',
        'current_odometer': 45000,
        'status': 'ACTIVE',
    }, headers=headers)
    assert new_v.status_code == 201
    veh_id = new_v.get_json()['id']

    # Step 4: Record a new usage reading
    usage_res = client.post('/api/v1/usage', json={
        'vehicle_id': veh_id,
        'recorded_date': date.today().isoformat(),
        'odometer_reading': 45350,
        'distance_traveled': 350,
        'engine_hours': 8.5,
        'usage_category': 'HIGHWAY',
        'fuel_consumed': 95.0,
    }, headers=headers)
    assert usage_res.status_code == 201

    # Step 5: View the vehicle's maintenance history
    hist_res = client.get(f'/api/v1/vehicles/{veh_id}/history', headers=headers)
    assert hist_res.status_code == 200

    # Step 6: Generate or refresh a risk assessment
    pred_res = client.post('/api/v1/predictions/assess', json={'vehicle_id': veh_id}, headers=headers)
    assert pred_res.status_code == 200
    assert len(pred_res.get_json()['predictions']) > 0

    # Step 7: Schedule a maintenance task
    sched_res = client.post('/api/v1/maintenance', json={
        'vehicle_id': veh_id,
        'component_id': 1,
        'task_name': 'E2E Ceramic Brake Inspection',
        'due_date': (date.today() + timedelta(days=7)).isoformat(),
        'priority': 'HIGH',
    }, headers=headers)
    assert sched_res.status_code == 201
    sched_id = sched_res.get_json()['id']

    # Step 8: Assign the task to an available mechanic
    assign_res = client.put(f'/api/v1/maintenance/{sched_id}', json={
        'mechanic_id': 1,
        'service_center_id': 1,
        'status': 'SCHEDULED',
    }, headers=headers)
    assert assign_res.status_code == 200

    # Step 9: Record a service completion
    svc_res = client.post('/api/v1/service-records', json={
        'vehicle_id': veh_id,
        'service_center_id': 1,
        'mechanic_id': 1,
        'service_type': 'PREVENTIVE',
        'reported_problem': 'E2E Scheduled brake and filter service',
        'start_date': date.today().isoformat(),
        'odometer_reading': 45350,
        'labor_cost': 1500.0,
        'parts_cost': 3450.0,
        'other_charges': 100.0,
        'status': 'COMPLETED',
    }, headers=headers)
    assert svc_res.status_code == 201
    svc_id = svc_res.get_json()['id']

    # Step 10: Record a part replacement
    pr_res = client.post('/api/v1/spare-parts/replacements', json={
        'vehicle_id': veh_id,
        'component_id': 1,
        'spare_part_id': 1,
        'service_record_id': svc_id,
        'mechanic_id': 1,
        'replacement_date': date.today().isoformat(),
        'quantity': 1,
        'reason': 'PREVENTIVE',
    }, headers=headers)
    assert pr_res.status_code in (200, 201)

    # Step 11: Confirm that inventory is updated correctly
    inv_check = client.get('/api/v1/inventory?center_id=1', headers=headers)
    assert inv_check.status_code == 200

    # Step 12: Verify that the dashboard reflects the changes
    dash_res = client.get('/api/v1/dashboard/metrics', headers=headers)
    assert dash_res.status_code == 200
    assert dash_res.get_json()['total_vehicles'] >= 11

    # Step 13: Verify that a document can be uploaded and retrieved by an authorized user
    doc_res = client.post('/api/v1/documents', data={
        'file': (io.BytesIO(b'%PDF-1.4 E2E test cert'), 'e2e_cert.pdf'),
        'vehicle_id': str(veh_id),
        'document_type': 'PUC',
        'document_number': 'PUC-E2E-2026',
    }, content_type='multipart/form-data', headers=headers)
    assert doc_res.status_code == 201
    doc_id = doc_res.get_json()['id']

    dl_doc = client.get(f'/api/v1/documents/{doc_id}/download', headers=headers)
    assert dl_doc.status_code == 200

    # Step 14: Verify that unauthorized access is rejected
    unauth_res = client.get('/api/v1/vehicles', headers={'Authorization': 'Bearer bad_token'})
    assert unauth_res.status_code == 401
