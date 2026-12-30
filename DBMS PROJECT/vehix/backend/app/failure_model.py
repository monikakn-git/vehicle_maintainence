"""Train vehicle-component condition estimates from recorded inspections."""
from bisect import bisect_left
from datetime import date, datetime, timedelta, timezone
import os
import uuid

import joblib
import numpy as np
from flask import current_app
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import GroupShuffleSplit
from sqlalchemy.orm import joinedload

from app.extensions import db

MODEL_FORMAT_VERSION = 3
MINIMUM_TRAINING_SAMPLES = 50
POSITIVE_CONDITIONS = ('POOR', 'CRITICAL', 'REPLACED')
NEGATIVE_CONDITIONS = ('GOOD', 'FAIR')
FEATURE_NAMES = (
    'odometer_km',
    'km_since_last_replacement',
    'days_since_last_replacement',
    'previous_failures',
    'average_daily_km',
    'service_interval_km',
    'service_interval_days',
    'component_criticality',
    'vehicle_age_years',
    'has_service_history',
)

CRITICALITY_VALUES = {'LOW': 1, 'MEDIUM': 2, 'HIGH': 3, 'CRITICAL': 4}


def build_feature_values(
    vehicle,
    component,
    odometer,
    last_service_km=None,
    last_service_date=None,
    previous_failures=None,
    average_daily_km=None,
    as_of=None,
):
    as_of = as_of or date.today()
    has_service_history = last_service_km is not None or last_service_date is not None
    km_since_service = max(0, odometer - last_service_km) if last_service_km is not None else 0
    days_since_service = max(0, (as_of - last_service_date).days) if last_service_date else 0
    missing_value = float('nan')
    return [
        float(odometer),
        float(km_since_service),
        float(days_since_service),
        float(previous_failures) if previous_failures is not None else missing_value,
        float(average_daily_km) if average_daily_km is not None else missing_value,
        float(component.service_interval_km or 0),
        float(component.service_interval_days or 0),
        float(CRITICALITY_VALUES.get(component.criticality, 2)),
        float(max(0, as_of.year - vehicle.year)),
        float(has_service_history),
    ]


def _artifact_path():
    return os.path.abspath(current_app.config['MODEL_ARTIFACT_PATH'])


def load_model_artifact():
    path = _artifact_path()
    if not os.path.isfile(path):
        return None

    artifact = joblib.load(path)
    synthetic = artifact.get('metadata', {}).get('synthetic')
    if current_app.config.get('ENVIRONMENT') == 'production' and synthetic is True:
        # Do not reuse a development/demo model left in a persistent volume.
        try:
            os.remove(path)
        except FileNotFoundError:
            pass
        return None
    if (
        artifact.get('format_version') != MODEL_FORMAT_VERSION
        or tuple(artifact.get('feature_names', ())) != FEATURE_NAMES
        or synthetic not in (True, False)
    ):
        return None
    return artifact


def _training_records():
    from app.models import (
        Component, InspectionOutcome, PartReplacement, Vehicle, VehicleUsage,
    )

    inspections = InspectionOutcome.query.options(
        joinedload(InspectionOutcome.vehicle),
        joinedload(InspectionOutcome.component),
        joinedload(InspectionOutcome.service_record),
    ).join(Vehicle).join(Component).filter(
        InspectionOutcome.component_id.isnot(None),
        InspectionOutcome.condition.in_(POSITIVE_CONDITIONS + NEGATIVE_CONDITIONS),
        InspectionOutcome.is_synthetic.is_(False),
    ).order_by(InspectionOutcome.inspection_date, InspectionOutcome.id).all()

    eligible_inspections = [
        outcome for outcome in inspections
        if outcome.vehicle and outcome.component and outcome.service_record
        and outcome.service_record.odometer_reading is not None
    ]
    if not eligible_inspections:
        return []

    vehicle_ids = {outcome.vehicle_id for outcome in eligible_inspections}
    latest_date = eligible_inspections[-1].inspection_date
    replacements = PartReplacement.query.filter(
        PartReplacement.vehicle_id.in_(vehicle_ids),
        PartReplacement.component_id.isnot(None),
        PartReplacement.replacement_date < latest_date,
    ).order_by(PartReplacement.replacement_date, PartReplacement.id).all()
    usage_records = VehicleUsage.query.filter(
        VehicleUsage.vehicle_id.in_(vehicle_ids),
        VehicleUsage.recorded_date < latest_date,
    ).order_by(VehicleUsage.vehicle_id, VehicleUsage.recorded_date).all()

    replacement_history = {}
    for record in replacements:
        replacement_history.setdefault(
            (record.vehicle_id, record.component_id), []
        ).append(record)

    replacement_dates = {}
    failure_prefixes = {}
    for key, history in replacement_history.items():
        replacement_dates[key] = [item.replacement_date for item in history]
        prefix = [0]
        for item in history:
            prefix.append(prefix[-1] + int(item.reason == 'FAILURE'))
        failure_prefixes[key] = prefix

    usage_by_vehicle = {}
    for reading in usage_records:
        usage_by_vehicle.setdefault(reading.vehicle_id, []).append(reading)
    usage_dates = {}
    usage_prefixes = {}
    for vehicle_id, readings in usage_by_vehicle.items():
        dates = [reading.recorded_date for reading in readings]
        prefix = [0]
        for reading in readings:
            prefix.append(prefix[-1] + (reading.distance_traveled or 0))
        usage_dates[vehicle_id] = dates
        usage_prefixes[vehicle_id] = prefix

    examples = []
    for outcome in eligible_inspections:
        vehicle = outcome.vehicle
        component = outcome.component
        inspection_date = outcome.inspection_date
        key = (outcome.vehicle_id, outcome.component_id)
        history = replacement_history.get(key, [])
        replacement_index = bisect_left(
            replacement_dates.get(key, []),
            inspection_date,
        )
        previous_replacement = history[replacement_index - 1] if replacement_index else None
        previous_failures = failure_prefixes.get(key, [0])[replacement_index]

        recent_usage_dates = usage_dates.get(outcome.vehicle_id, [])
        usage_start = inspection_date - timedelta(days=30)
        usage_start_index = bisect_left(recent_usage_dates, usage_start)
        usage_end_index = bisect_left(recent_usage_dates, inspection_date)
        has_recent_usage = usage_end_index > usage_start_index
        daily_distance = None
        if has_recent_usage:
            usage_prefix = usage_prefixes[outcome.vehicle_id]
            usage_distance = usage_prefix[usage_end_index] - usage_prefix[usage_start_index]
            daily_distance = float(usage_distance) / 30

        features = build_feature_values(
            vehicle=vehicle,
            component=component,
            odometer=outcome.service_record.odometer_reading,
            last_service_km=(
                previous_replacement.odometer_reading if previous_replacement else None
            ),
            last_service_date=(
                previous_replacement.replacement_date if previous_replacement else None
            ),
            previous_failures=previous_failures,
            average_daily_km=daily_distance,
            as_of=inspection_date,
        )
        examples.append((
            features,
            int(outcome.condition in POSITIVE_CONDITIONS),
            outcome.vehicle_id,
        ))
    return examples


def model_status():
    artifact = load_model_artifact()
    from app.models import Component, InspectionOutcome, Vehicle

    eligible = InspectionOutcome.query.join(Vehicle).join(Component).filter(
        InspectionOutcome.component_id.isnot(None),
        InspectionOutcome.condition.in_(POSITIVE_CONDITIONS + NEGATIVE_CONDITIONS),
        InspectionOutcome.is_synthetic.is_(False),
    )
    sample_count = eligible.count()
    positive_count = eligible.filter(
        InspectionOutcome.condition.in_(POSITIVE_CONDITIONS)
    ).count()
    vehicle_count = db.session.query(
        db.func.count(db.func.distinct(InspectionOutcome.vehicle_id))
    ).join(Vehicle).join(Component).filter(
        InspectionOutcome.component_id.isnot(None),
        InspectionOutcome.condition.in_(POSITIVE_CONDITIONS + NEGATIVE_CONDITIONS),
        InspectionOutcome.is_synthetic.is_(False),
    ).scalar() or 0
    negative_count = sample_count - positive_count
    real_training_ready = (
        sample_count >= MINIMUM_TRAINING_SAMPLES
        and positive_count >= 5
        and negative_count >= 5
        and vehicle_count >= 5
    )
    if artifact is not None:
        return {
            'trained': True,
            **artifact['metadata'],
            'recorded_sample_count': sample_count,
            'real_training_ready': real_training_ready,
        }
    return {
        'trained': False,
        'training_data_source': 'Recorded vehicle inspection outcomes',
        'label': 'Inspection outcome requires repair (POOR, CRITICAL, or REPLACED)',
        'sample_count': sample_count,
        'repair_needed_count': positive_count,
        'acceptable_count': negative_count,
        'vehicle_count': vehicle_count,
        'minimum_samples_required': MINIMUM_TRAINING_SAMPLES,
        'training_ready': real_training_ready,
        'real_training_ready': real_training_ready,
        'training_data_note': (
            'No trained model is available. Training requires at least 50 recorded inspections, '
            'at least five repair-needed and five acceptable outcomes, and records from five vehicles. '
            'Demo readings are not used.'
        ),
    }


def _fit_imputation_values(feature_rows):
    imputation_values = np.zeros(feature_rows.shape[1], dtype=float)
    for index, column in enumerate(feature_rows.T):
        observed_values = column[~np.isnan(column)]
        if observed_values.size:
            imputation_values[index] = float(np.median(observed_values))
    return imputation_values


def _impute_missing_values(feature_rows, imputation_values):
    return np.where(np.isnan(feature_rows), imputation_values, feature_rows)


def predict_failure_probability(artifact, feature_values):
    features = np.asarray(feature_values, dtype=float)
    imputation_values = np.asarray(artifact['imputation_values'], dtype=float)
    features = _impute_missing_values(features, imputation_values)
    probability = artifact['model'].predict_proba(
        features.reshape(1, -1)
    )[0][1]
    return float(probability)


def generate_synthetic_examples(vehicle_count=600, samples_per_vehicle=20, random_seed=42):
    """Generate an in-memory prototype set using explicit simulated risk assumptions."""
    rng = np.random.default_rng(random_seed)
    examples = []
    for vehicle_id in range(1, vehicle_count + 1):
        vehicle_age = int(rng.integers(1, 21))
        criticality = int(rng.integers(1, 5))
        for _ in range(samples_per_vehicle):
            odometer = float(rng.integers(5000, 300001))
            interval_km = float(rng.choice([0, 10000, 15000, 20000, 30000, 50000]))
            interval_days = float(rng.choice([0, 90, 180, 365, 540, 730]))
            has_history = bool(rng.integers(0, 2))
            km_since_replacement = (
                float(rng.uniform(0, min(odometer, interval_km * 1.8)))
                if has_history and interval_km
                else 0.0
            )
            days_since_replacement = (
                float(rng.uniform(0, max(interval_days * 1.8, 900)))
                if has_history
                else 0.0
            )
            previous_failures = float(rng.integers(0, 5))
            average_daily_km = (
                float(rng.uniform(0, 400)) if rng.random() >= 0.08 else float('nan')
            )
            km_pressure = max(
                km_since_replacement / max(interval_km, 15000) - 0.75,
                0.0,
            )
            day_pressure = max(
                days_since_replacement / max(interval_days, 365) - 0.75,
                0.0,
            )
            usage_pressure = (
                max(average_daily_km - 120, 0) / 500
                if np.isfinite(average_daily_km)
                else 0.0
            )
            log_odds = (
                -2.0
                + 1.25 * km_pressure
                + 0.9 * day_pressure
                + 0.38 * previous_failures
                + 0.08 * max(vehicle_age - 6, 0)
                + 0.22 * (criticality - 2)
                + 0.25 * usage_pressure
            )
            failure_probability = 1 / (1 + np.exp(-log_odds))
            label = int(rng.random() < failure_probability)
            examples.append((
                [
                    odometer,
                    km_since_replacement,
                    days_since_replacement,
                    previous_failures,
                    average_daily_km,
                    interval_km,
                    interval_days,
                    float(criticality),
                    float(vehicle_age),
                    float(has_history),
                ],
                label,
                vehicle_id,
            ))
    return examples


def _train_and_persist(examples, *, synthetic):
    sample_count = len(examples)
    if sample_count < MINIMUM_TRAINING_SAMPLES:
        raise ValueError(
            f'At least {MINIMUM_TRAINING_SAMPLES} recorded inspections are required; '
            f'only {sample_count} are available.'
        )

    feature_rows = np.asarray([row for row, _, _ in examples], dtype=float)
    labels = np.asarray([label for _, label, _ in examples], dtype=int)
    groups = np.asarray([vehicle_id for _, _, vehicle_id in examples])
    positive_count = int(labels.sum())
    negative_count = sample_count - positive_count
    if positive_count < 5 or negative_count < 5:
        raise ValueError(
            'Training requires at least five repair-needed and five acceptable examples.'
        )
    vehicle_count = int(len(np.unique(groups)))
    if vehicle_count < 5:
        raise ValueError('Training requires examples from at least five vehicles.')

    split = GroupShuffleSplit(n_splits=30, test_size=0.2, random_state=42)
    split_indices = next(
        (
            (train_indices, test_indices)
            for train_indices, test_indices in split.split(feature_rows, labels, groups)
            if len(np.unique(labels[train_indices])) == 2
            and len(np.unique(labels[test_indices])) == 2
        ),
        None,
    )
    if split_indices is None:
        raise ValueError(
            'Could not create a vehicle-separated holdout containing both outcomes. '
            'Add more labeled examples across vehicles.'
        )
    train_indices, test_indices = split_indices

    evaluation_imputation_values = _fit_imputation_values(feature_rows[train_indices])
    evaluation_train_rows = _impute_missing_values(
        feature_rows[train_indices], evaluation_imputation_values
    )
    evaluation_test_rows = _impute_missing_values(
        feature_rows[test_indices], evaluation_imputation_values
    )
    parameters = {
        'n_estimators': 240,
        'max_depth': 8,
        'min_samples_leaf': 4,
        'class_weight': 'balanced',
        'random_state': 42,
        'n_jobs': 1,
    }
    evaluation_model = RandomForestClassifier(**parameters)
    evaluation_model.fit(evaluation_train_rows, labels[train_indices])
    test_probabilities = evaluation_model.predict_proba(evaluation_test_rows)[:, 1]
    test_predictions = (test_probabilities >= 0.5).astype(int)
    metrics = {
        'holdout_accuracy': round(float(accuracy_score(labels[test_indices], test_predictions)), 4),
        'holdout_precision': round(float(precision_score(labels[test_indices], test_predictions, zero_division=0)), 4),
        'holdout_recall': round(float(recall_score(labels[test_indices], test_predictions, zero_division=0)), 4),
        'holdout_roc_auc': round(float(roc_auc_score(labels[test_indices], test_probabilities)), 4),
    }

    imputation_values = _fit_imputation_values(feature_rows)
    complete_feature_rows = _impute_missing_values(feature_rows, imputation_values)
    model = RandomForestClassifier(**parameters)
    model.fit(complete_feature_rows, labels)
    metadata = {
        'model_version': (
            f'condition-rf-{"demo" if synthetic else "real"}-'
            f'{date.today().strftime("%Y%m%d")}-{uuid.uuid4().hex[:8]}'
        ),
        'trained_at': datetime.now(timezone.utc).isoformat(),
        'algorithm': 'RandomForestClassifier',
        'label': 'Inspection outcome requires repair',
        'training_data_source': (
            'Prototype examples generated in memory'
            if synthetic else 'Recorded vehicle inspection outcomes'
        ),
        'synthetic': synthetic,
        'sample_count': sample_count,
        'synthetic_vehicle_count': vehicle_count if synthetic else 0,
        'repair_needed_count': positive_count,
        'acceptable_count': negative_count,
        'vehicle_count': vehicle_count,
        'training_ready': True,
        'metrics': metrics,
        'training_data_note': (
            (
                'This prototype was trained on generated examples whose labels follow assumed '
                'risk patterns. Holdout metrics measure fit to those assumptions only, not real '
                'vehicle accuracy. Retrain on verified inspection outcomes before operational use.'
            )
            if synthetic else (
                'Trained on recorded inspection outcomes and evaluated on held-out vehicles. '
                'The score estimates the probability of a repair-needed inspection result from vehicle '
                'history; it is not a guaranteed prediction of a future breakdown.'
            )
        ),
    }
    artifact = {
        'format_version': MODEL_FORMAT_VERSION,
        'feature_names': FEATURE_NAMES,
        'imputation_values': imputation_values,
        'model': model,
        'metadata': metadata,
    }

    path = _artifact_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    temporary_path = f'{path}.{uuid.uuid4().hex}.tmp'
    try:
        joblib.dump(artifact, temporary_path)
        os.replace(temporary_path, path)
    finally:
        if os.path.exists(temporary_path):
            os.remove(temporary_path)

    return metadata


def train_failure_model():
    return _train_and_persist(_training_records(), synthetic=False)


def train_synthetic_failure_model():
    return _train_and_persist(generate_synthetic_examples(), synthetic=True)


def generate_synthetic_demo_predictions(artifact, vehicle_count=3, samples_per_vehicle=4):
    examples = generate_synthetic_examples(
        vehicle_count=vehicle_count,
        samples_per_vehicle=samples_per_vehicle,
        random_seed=20261127,
    )
    results = []
    for index, (features, label, vehicle_id) in enumerate(examples, start=1):
        probability = predict_failure_probability(artifact, features)
        score = round(probability * 100, 2)
        if score >= 75:
            category = 'CRITICAL'
        elif score >= 50:
            category = 'HIGH'
        elif score >= 25:
            category = 'MODERATE'
        else:
            category = 'LOW'
        results.append({
            'sample_id': index,
            'simulated_vehicle': f'SIM-{vehicle_id:03d}',
            'risk_score': score,
            'repair_needed_probability': probability,
            'risk_category': category,
            'simulated_target': 'REPAIR_NEEDED' if label else 'ACCEPTABLE',
            'input_data': {
                name: (None if np.isnan(value) else value)
                for name, value in zip(FEATURE_NAMES, features)
            },
        })
    return results
