"""Seed synthetic completed service history without changing existing records."""
import argparse
from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta
from decimal import Decimal
import hashlib
import random
import re
import sys

from app import create_app
from app.extensions import db
from app.models import Component, Mechanic, ServiceCenter, ServiceRecord, Vehicle


REFERENCE_DATE = date(2026, 12, 8)
MECHANIC_CODES = tuple(f'MECH{number:03d}' for number in range(1, 9))
SERVICE_CENTER_CODES = ('DEMO01', 'SC001', 'SC002', 'SC003', 'SC004')

ACTIVITIES = {
    'general': {
        'component_category': 'OTHER',
        'service_type': 'ROUTINE',
        'label': 'general vehicle servicing',
        'reported_problem': '[SYNTHETIC] Scheduled general maintenance; no real customer complaint is represented.',
        'findings': '[SYNTHETIC] A general multi-point maintenance check is represented for demonstration only.',
        'work_performed': '[SYNTHETIC] General maintenance checks recorded as a sample; no actual repair or part replacement is claimed.',
        'specializations': ('general maintenance', 'fleet maintenance'),
        'powertrain_specific': False,
    },
    'brakes': {
        'component_category': 'BRAKES',
        'service_type': 'INSPECTION',
        'label': 'brake system inspection',
        'reported_problem': '[SYNTHETIC] Scheduled brake condition review; no real customer complaint is represented.',
        'findings': '[SYNTHETIC] Brake system condition check represented; no measured real-world defect is recorded.',
        'work_performed': '[SYNTHETIC] Brake components inspected and condition noted; no replacement or stock movement was created.',
        'specializations': ('brakes and suspension', 'fleet maintenance'),
        'powertrain_specific': False,
    },
    'tyres': {
        'component_category': 'TYRES',
        'service_type': 'INSPECTION',
        'label': 'tyre and wheel inspection',
        'reported_problem': '[SYNTHETIC] Scheduled tyre and wheel review; no real customer complaint is represented.',
        'findings': '[SYNTHETIC] Tyre condition and wheel assembly check represented for demonstration only.',
        'work_performed': '[SYNTHETIC] Tyres and wheels inspected; no tyre replacement or inventory movement was created.',
        'specializations': ('fleet maintenance', 'general maintenance', 'brakes and suspension'),
        'powertrain_specific': False,
    },
    'electrical': {
        'component_category': 'ELECTRICAL',
        'service_type': 'INSPECTION',
        'label': 'electrical and low-voltage battery inspection',
        'reported_problem': '[SYNTHETIC] Scheduled electrical system review; no real customer complaint is represented.',
        'findings': '[SYNTHETIC] Electrical connections and applicable low-voltage battery checks represented; no real readings are recorded.',
        'work_performed': '[SYNTHETIC] Electrical system inspected at a high level; no traction-battery or wiring replacement is claimed.',
        'specializations': ('electrical systems', 'diagnostics', 'advanced diagnostics'),
        'powertrain_specific': False,
    },
    'suspension': {
        'component_category': 'SUSPENSION',
        'service_type': 'PREVENTIVE',
        'label': 'suspension maintenance inspection',
        'reported_problem': '[SYNTHETIC] Scheduled suspension condition review; no real customer complaint is represented.',
        'findings': '[SYNTHETIC] Suspension and mounting points checked in this synthetic maintenance scenario.',
        'work_performed': '[SYNTHETIC] Suspension inspected and preventive checks recorded; no component replacement was created.',
        'specializations': ('brakes and suspension', 'fleet maintenance'),
        'powertrain_specific': False,
    },
    'steering': {
        'component_category': 'STEERING',
        'service_type': 'INSPECTION',
        'label': 'steering system inspection',
        'reported_problem': '[SYNTHETIC] Scheduled steering system review; no real customer complaint is represented.',
        'findings': '[SYNTHETIC] Steering linkage and control check represented for demonstration only.',
        'work_performed': '[SYNTHETIC] Steering system inspected; no real adjustment or part replacement is claimed.',
        'specializations': ('brakes and suspension', 'fleet maintenance', 'general maintenance'),
        'powertrain_specific': False,
    },
    'diagnostics': {
        'component_category': 'OTHER',
        'service_type': 'INSPECTION',
        'label': 'general vehicle diagnostics',
        'reported_problem': '[SYNTHETIC] Scheduled diagnostic review; no real fault report is represented.',
        'findings': '[SYNTHETIC] General diagnostic assessment represented without claiming a real fault code or test result.',
        'work_performed': '[SYNTHETIC] General checks recorded as a sample; no control module or component was changed.',
        'specializations': ('diagnostics', 'advanced diagnostics', 'general maintenance'),
        'powertrain_specific': False,
    },
    'cooling': {
        'component_category': 'COOLING',
        'service_type': 'PREVENTIVE',
        'label': 'cooling system maintenance',
        'reported_problem': '[SYNTHETIC] Scheduled cooling system review; no real customer complaint is represented.',
        'findings': '[SYNTHETIC] Cooling circuit condition check represented for a compatible conventional vehicle.',
        'work_performed': '[SYNTHETIC] Cooling system inspected for demonstration; no fluid or component replacement is claimed.',
        'specializations': ('engine service', 'fleet maintenance', 'general maintenance'),
        'powertrain_specific': True,
    },
    'transmission': {
        'component_category': 'TRANSMISSION',
        'service_type': 'INSPECTION',
        'label': 'transmission inspection',
        'reported_problem': '[SYNTHETIC] Scheduled transmission review; no real customer complaint is represented.',
        'findings': '[SYNTHETIC] Transmission inspection represented for a compatible conventional vehicle.',
        'work_performed': '[SYNTHETIC] Transmission condition checked for demonstration; no adjustment or part replacement is claimed.',
        'specializations': ('transmission service', 'engine service', 'general maintenance'),
        'powertrain_specific': True,
    },
}

UNIVERSAL_ACTIVITIES = (
    'general',
    'brakes',
    'tyres',
    'electrical',
    'suspension',
    'steering',
    'diagnostics',
)

COST_RANGES = {
    'general': ((500, 900), (0, 1800), (0, 250)),
    'brakes': ((600, 1300), (200, 3500), (0, 300)),
    'tyres': ((300, 900), (0, 3500), (0, 200)),
    'electrical': ((400, 1200), (0, 2000), (0, 250)),
    'suspension': ((800, 1800), (300, 5000), (0, 300)),
    'steering': ((500, 1200), (300, 3000), (0, 200)),
    'diagnostics': ((300, 900), (0, 300), (0, 200)),
    'cooling': ((800, 1600), (200, 4000), (0, 300)),
    'transmission': ((800, 2000), (500, 4000), (0, 300)),
}

COST_MULTIPLIERS = {
    'motorcycle': Decimal('0.65'),
    'passenger': Decimal('1.0'),
    'commercial': Decimal('2.0'),
}

MODEL_POWERTRAIN_EXPECTATIONS = (
    (('tata prima',), {'TRUCK', 'PICKUP'}, {'DIESEL'}),
    (('ather 450x',), {'MOTORCYCLE'}, {'ELECTRIC'}),
    (('chetak',), {'MOTORCYCLE'}, {'ELECTRIC'}),
    (('pulsar',), {'MOTORCYCLE'}, {'PETROL'}),
    (('splendor',), {'MOTORCYCLE'}, {'PETROL'}),
    (('classic 350',), {'MOTORCYCLE'}, {'PETROL'}),
)

PLACEHOLDER_MODEL_MARKERS = ('sdfsdf', 'unknown model', 'test vehicle')


def _powertrain_quality(vehicle):
    description = f'{vehicle.make or ""} {vehicle.model or ""}'.strip().casefold()
    for model_tokens, expected_types, expected_fuels in MODEL_POWERTRAIN_EXPECTATIONS:
        if any(token in description for token in model_tokens):
            if vehicle.vehicle_type not in expected_types or vehicle.fuel_type not in expected_fuels:
                expected = '/'.join(sorted(expected_types)) + ' with ' + '/'.join(sorted(expected_fuels))
                actual = f'{vehicle.vehicle_type}/{vehicle.fuel_type}'
                return False, (
                    f'{vehicle.registration_number}: model "{description}" suggests {expected}, '
                    f'but stored values are {actual}; powertrain-specific activities suppressed.'
                )
            return True, None

    if any(marker in description for marker in PLACEHOLDER_MODEL_MARKERS):
        return False, (
            f'{vehicle.registration_number}: model "{description}" is placeholder or unverifiable; '
            'powertrain-specific activities suppressed.'
        )

    if vehicle.fuel_type == 'ELECTRIC':
        return False, None
    if vehicle.fuel_type not in ('PETROL', 'DIESEL'):
        return False, None
    return True, None


def _vehicle_profile(vehicle):
    if vehicle.vehicle_type == 'MOTORCYCLE':
        return 'motorcycle'
    if vehicle.vehicle_type in ('TRUCK', 'BUS', 'VAN', 'PICKUP'):
        return 'commercial'
    return 'passenger'


def _activity_pool(vehicle, powertrain_is_consistent):
    keys = list(UNIVERSAL_ACTIVITIES)
    if (
        powertrain_is_consistent
        and vehicle.vehicle_type in ('TRUCK', 'BUS', 'VAN', 'PICKUP')
        and vehicle.fuel_type in ('PETROL', 'DIESEL')
    ):
        keys.extend(('cooling', 'transmission'))
    return keys


def _select_activities(vehicle, count, powertrain_is_consistent, component_categories):
    candidates = [
        key for key in _activity_pool(vehicle, powertrain_is_consistent)
        if ACTIVITIES[key]['component_category'] in component_categories
        and (not ACTIVITIES[key]['powertrain_specific'] or powertrain_is_consistent)
    ]
    if len(candidates) < count:
        raise ValueError(
            f'{vehicle.registration_number}: only {len(candidates)} compatible active-component '
            f'activities are available, but {count} are required.'
        )

    digest = hashlib.sha256(vehicle.registration_number.encode('utf-8')).hexdigest()
    offset = int(digest[:8], 16) % len(candidates)
    rotated = candidates[offset:] + candidates[:offset]
    return rotated[:count]


def _service_dates(vehicle, existing_records, count):
    year_start = date(vehicle.year, 1, 1)
    available_start = max(
        year_start,
        vehicle.registration_date or year_start,
    )
    if existing_records:
        first_existing_date = min(record.start_date.date() for record in existing_records)
        available_end = first_existing_date - timedelta(days=1)
        available_start = max(available_start, available_end - timedelta(days=365 * 3))
    else:
        available_end = REFERENCE_DATE - timedelta(days=30)
        available_start = max(available_start, available_end - timedelta(days=365 * 3))

    span_days = (available_end - available_start).days
    if span_days < count + 1:
        raise ValueError(
            f'{vehicle.registration_number}: insufficient past date range for {count} '
            'chronologically distinct synthetic services.'
        )

    result = []
    for index in range(count):
        offset = span_days * (index + 1) // (count + 1)
        service_date = available_start + timedelta(days=offset)
        if service_date >= REFERENCE_DATE or (result and service_date <= result[-1]):
            raise ValueError(
                f'{vehicle.registration_number}: generated service dates are not strictly increasing and in the past.'
            )
        result.append(service_date)
    return result


def _service_odometers(vehicle, existing_records, count):
    current_odometer = vehicle.current_odometer
    if current_odometer <= 0:
        raise ValueError(
            f'{vehicle.registration_number}: current odometer must be positive to synthesize history.'
        )

    profile = _vehicle_profile(vehicle)
    base_interval = {
        'motorcycle': 3000,
        'passenger': 8000,
        'commercial': 20000,
    }[profile]

    if existing_records:
        preceding_limit = min(
            current_odometer + 1,
            min(record.odometer_reading for record in existing_records),
        )
        interval = min(base_interval, preceding_limit // (count + 1))
        readings = [interval * index for index in range(1, count + 1)]
    else:
        interval = min(base_interval, current_odometer // (count + 1))
        readings = [
            current_odometer - interval * (count - index)
            for index in range(count)
        ]

    if interval <= 0 or any(value <= 0 for value in readings):
        raise ValueError(
            f'{vehicle.registration_number}: insufficient odometer range for increasing service readings.'
        )
    if any(value > current_odometer for value in readings):
        raise ValueError(
            f'{vehicle.registration_number}: generated odometer exceeds the current reading.'
        )
    if any(left >= right for left, right in zip(readings, readings[1:])):
        raise ValueError(
            f'{vehicle.registration_number}: generated odometer readings are not strictly increasing.'
        )
    if existing_records and readings[-1] >= min(
        record.odometer_reading for record in existing_records
    ):
        raise ValueError(
            f'{vehicle.registration_number}: generated readings would not precede existing history.'
        )
    return readings, interval


def _service_code(registration_number, ordinal):
    digest = hashlib.sha256(registration_number.strip().upper().encode('utf-8')).hexdigest()
    return f'SYN-{digest[:10].upper()}-{ordinal:03d}'


def _unique_service_code(registration_number, ordinal, used_codes):
    skipped = []
    while ordinal <= 999:
        code = _service_code(registration_number, ordinal)
        if code not in used_codes:
            used_codes.add(code)
            return code, skipped
        skipped.append(code)
        ordinal += 1
    raise ValueError(
        f'Unable to allocate a unique service code for {registration_number}.'
    )


def _amount(rng, bounds, multiplier):
    low, high = bounds
    scaled_low = int(Decimal(low) * multiplier)
    scaled_high = max(scaled_low, int(Decimal(high) * multiplier))
    return Decimal(rng.randint(scaled_low, scaled_high)).quantize(Decimal('0.01'))


def _costs(registration_number, ordinal, activity_key, profile):
    digest = hashlib.sha256(
        f'{registration_number}|{ordinal}|{activity_key}'.encode('utf-8')
    ).hexdigest()
    rng = random.Random(int(digest[:16], 16))
    labor_range, parts_range, other_range = COST_RANGES[activity_key]
    multiplier = COST_MULTIPLIERS[profile]
    labor_cost = _amount(rng, labor_range, multiplier)
    parts_cost = _amount(rng, parts_range, multiplier)
    other_charges = _amount(rng, other_range, multiplier)
    return labor_cost, parts_cost, other_charges


def _select_mechanic(activity_key, mechanics, registration_number, ordinal):
    if not mechanics:
        return None

    preferences = ACTIVITIES[activity_key]['specializations']
    ranked = []
    for mechanic in mechanics:
        specialization = (mechanic.specialization or '').casefold()
        rank = next(
            (index for index, preference in enumerate(preferences) if preference in specialization),
            len(preferences),
        )
        ranked.append((rank, mechanic.employee_id, mechanic))
    ranked.sort(key=lambda item: (item[0], item[1]))
    best_rank = ranked[0][0]
    best_matches = [item[2] for item in ranked if item[0] == best_rank]
    digest = hashlib.sha256(
        f'{registration_number}|{activity_key}|{ordinal}'.encode('utf-8')
    ).hexdigest()
    return best_matches[int(digest[:8], 16) % len(best_matches)]


def _resolve_center(vehicle, existing_records, available_centers, warnings):
    assigned = vehicle.service_center
    if assigned and assigned.is_active and assigned.code in available_centers:
        return assigned
    if assigned:
        warnings.add(
            f'{vehicle.registration_number}: assigned service center {assigned.code} is '
            'missing, inactive, or outside the requested center catalog; new records use NULL.'
        )

    historical_codes = {
        record.service_center.code
        for record in existing_records
        if record.service_center and record.service_center.is_active
        and record.service_center.code in available_centers
    }
    if len(historical_codes) == 1:
        return available_centers[next(iter(historical_codes))]
    if len(historical_codes) > 1:
        warnings.add(
            f'{vehicle.registration_number}: existing history spans multiple service centers; '
            'new records have no center assignment.'
        )
        return None
    return None


def _record_snapshot(record):
    vehicle = record.vehicle
    center = record.service_center
    mechanic = record.mechanic
    return (
        record.id,
        record.service_code,
        vehicle.registration_number if vehicle else None,
        record.service_type,
        record.status,
        record.start_date,
        record.completion_date,
        record.odometer_reading,
        record.labor_cost,
        record.parts_cost,
        record.other_charges,
        record.total_cost,
        record.reported_problem,
        record.inspection_findings,
        record.work_performed,
        record.next_service_date,
        record.next_service_km,
        center.code if center else None,
        mechanic.employee_id if mechanic else None,
        record.invoice_number,
        record.notes,
        record.created_at,
        record.updated_at,
    )


def seed_synthetic_service_history(dry_run=False):
    """Add only enough synthetic completed records for each vehicle to reach three."""
    session = db.session
    warnings = set()
    created = []
    skipped_record_codes = set()
    skipped_existing_codes = 0
    skipped_vehicle_codes = []
    brought_up_codes = []
    generated_by_vehicle = Counter()
    generated_by_center = Counter()
    generated_by_mechanic = Counter()
    synthetic_labor_cost = Decimal('0.00')
    synthetic_parts_cost = Decimal('0.00')
    synthetic_other_cost = Decimal('0.00')

    try:
        session.begin()
        vehicles = Vehicle.query.order_by(Vehicle.registration_number).all()
        existing_records = ServiceRecord.query.order_by(
            ServiceRecord.start_date,
            ServiceRecord.service_code,
        ).all()
        original_snapshots = [_record_snapshot(record) for record in existing_records]
        existing_total = len(existing_records)
        skipped_record_codes = {
            record.service_code
            for record in existing_records
            if record.service_code
            and re.fullmatch(r'SYN-[A-F0-9]{10}-\d{3}', record.service_code)
            and (record.notes or '').startswith(
                '[SYNTHETIC] Cost values are service estimates only.'
            )
        }
        skipped_existing_codes = len(skipped_record_codes)
        completed_by_registration = Counter(
            record.vehicle.registration_number
            for record in existing_records
            if record.status == 'COMPLETED' and record.vehicle is not None
        )
        records_by_registration = defaultdict(list)
        for record in existing_records:
            if record.vehicle is not None:
                records_by_registration[record.vehicle.registration_number].append(record)

        used_codes = {
            record.service_code
            for record in existing_records
            if record.service_code
        }
        active_components = Component.query.filter_by(is_active=True).order_by(
            Component.category,
            Component.name,
        ).all()
        active_categories = {component.category for component in active_components}

        center_rows = ServiceCenter.query.filter(
            ServiceCenter.code.in_(SERVICE_CENTER_CODES)
        ).all()
        available_centers = {
            center.code: center for center in center_rows if center.is_active
        }
        missing_center_codes = set(SERVICE_CENTER_CODES) - set(available_centers)
        if missing_center_codes:
            warnings.add(
                'Requested existing service-center codes missing or inactive: '
                + ', '.join(sorted(missing_center_codes))
                + '.'
            )
        for center_code in SERVICE_CENTER_CODES:
            generated_by_center[center_code] = 0

        mechanics = Mechanic.query.filter(
            Mechanic.employee_id.in_(MECHANIC_CODES),
            Mechanic.is_active.is_(True),
        ).order_by(Mechanic.employee_id).all()
        found_mechanic_codes = {mechanic.employee_id for mechanic in mechanics}
        missing_mechanic_codes = set(MECHANIC_CODES) - found_mechanic_codes
        if missing_mechanic_codes:
            warnings.add(
                'Requested existing mechanics missing or inactive: '
                + ', '.join(sorted(missing_mechanic_codes))
                + '.'
            )
        if not mechanics:
            warnings.add('No requested active mechanics are available; mechanic_id will be NULL.')

        conflicts = []
        placeholder_models = []
        no_component_links = []
        no_registration_dates = []
        no_center_assignments = []
        for vehicle in vehicles:
            powertrain_consistent, conflict_warning = _powertrain_quality(vehicle)
            if conflict_warning:
                conflicts.append(conflict_warning)
            description = f'{vehicle.make or ""} {vehicle.model or ""}'.casefold()
            if any(marker in description for marker in PLACEHOLDER_MODEL_MARKERS):
                placeholder_models.append(vehicle.registration_number)
            needs_service = completed_by_registration[vehicle.registration_number] < 3
            if needs_service:
                if vehicle.registration_date is None:
                    no_registration_dates.append(vehicle.registration_number)
                if not any(component.is_active for component in vehicle.components):
                    no_component_links.append(vehicle.registration_number)
                if (
                    vehicle.service_center is None
                    and not records_by_registration[vehicle.registration_number]
                ):
                    no_center_assignments.append(vehicle.registration_number)

            history = records_by_registration[vehicle.registration_number]
            ordered_history = sorted(history, key=lambda record: record.start_date)
            for earlier, later in zip(ordered_history, ordered_history[1:]):
                if later.odometer_reading < earlier.odometer_reading:
                    warnings.add(
                        f'{vehicle.registration_number}: existing odometer readings decrease '
                        'with service dates; new records will be placed before existing history if possible.'
                    )
                    break
                if later.start_date.date() > REFERENCE_DATE:
                    warnings.add(
                        f'{vehicle.registration_number}: existing service history contains a future start date.'
                    )
                    break

        if conflicts:
            warnings.update(conflicts)
        if placeholder_models:
            warnings.add(
                'Placeholder or unverifiable model descriptions found for registrations: '
                + ', '.join(sorted(placeholder_models))
                + '; powertrain-specific activities were suppressed.'
            )
        if no_component_links:
            warnings.add(
                'No vehicle-specific active-component links for '
                + ', '.join(sorted(no_component_links))
                + '; service activities use only the global active component catalog and do not create links.'
            )
        if no_registration_dates:
            warnings.add(
                'registration_date is missing for '
                + ', '.join(sorted(no_registration_dates))
                + '; model year was used as the earliest possible date.'
            )
        if no_center_assignments:
            warnings.add(
                'No service-center assignment exists for eligible registrations: '
                + ', '.join(sorted(no_center_assignments))
                + '; their service-center relationship remains NULL.'
            )

        for vehicle in vehicles:
            registration = vehicle.registration_number
            completed_count = completed_by_registration[registration]
            if completed_count >= 3:
                skipped_vehicle_codes.append(registration)
                continue

            missing_count = 3 - completed_count
            history = records_by_registration[registration]
            powertrain_consistent, _ = _powertrain_quality(vehicle)
            linked_active_categories = {
                component.category
                for component in vehicle.components
                if component.is_active
            }
            compatible_categories = (
                linked_active_categories if linked_active_categories else active_categories
            )

            try:
                activities = _select_activities(
                    vehicle,
                    missing_count,
                    powertrain_consistent,
                    compatible_categories,
                )
                service_dates = _service_dates(vehicle, history, missing_count)
                odometer_readings, interval_km = _service_odometers(
                    vehicle,
                    history,
                    missing_count,
                )
                center = _resolve_center(
                    vehicle,
                    history,
                    available_centers,
                    warnings,
                )
            except ValueError as error:
                warnings.add(str(error))
                continue

            profile = _vehicle_profile(vehicle)
            candidate_records = []
            ordinal = completed_count + 1
            for activity_key, service_date, odometer_reading in zip(
                activities,
                service_dates,
                odometer_readings,
            ):
                service_code, code_skips = _unique_service_code(
                    registration,
                    ordinal,
                    used_codes,
                )
                skipped_record_codes.update(code_skips)
                skipped_existing_codes = len(skipped_record_codes)
                ordinal += len(code_skips) + 1

                activity = ACTIVITIES[activity_key]
                mechanic = _select_mechanic(
                    activity_key,
                    mechanics,
                    registration,
                    ordinal,
                )
                labor_cost, parts_cost, other_charges = _costs(
                    registration,
                    ordinal,
                    activity_key,
                    profile,
                )
                total_cost = labor_cost + parts_cost + other_charges
                start_date = datetime.combine(service_date, time(hour=9))
                completion_date = start_date + timedelta(hours=2)
                next_service_date = service_date + timedelta(days=180)
                next_service_km = odometer_reading + interval_km

                record = ServiceRecord(
                    service_code=service_code,
                    vehicle=vehicle,
                    service_center=center,
                    mechanic=mechanic,
                    service_type=activity['service_type'],
                    reported_problem=activity['reported_problem'],
                    inspection_findings=activity['findings'],
                    work_performed=activity['work_performed'],
                    start_date=start_date,
                    completion_date=completion_date,
                    odometer_reading=odometer_reading,
                    labor_cost=labor_cost,
                    parts_cost=parts_cost,
                    other_charges=other_charges,
                    total_cost=total_cost,
                    status='COMPLETED',
                    next_service_date=next_service_date,
                    next_service_km=next_service_km,
                    notes=(
                        '[SYNTHETIC] Cost values are service estimates only. '
                        'No invoice, inventory movement, part replacement, inspection outcome, '
                        'vehicle usage, owner, or vehicle record was created or changed.'
                    ),
                    invoice_number=None,
                )
                session.add(record)
                candidate_records.append(record)
                generated_by_vehicle[registration] += 1
                generated_by_center[center.code if center else 'UNASSIGNED'] += 1
                generated_by_mechanic[
                    mechanic.employee_id if mechanic else 'UNASSIGNED'
                ] += 1
                synthetic_labor_cost += labor_cost
                synthetic_parts_cost += parts_cost
                synthetic_other_cost += other_charges
                created.append({
                    'service_code': service_code,
                    'registration': registration,
                    'service_center': center.code if center else 'UNASSIGNED',
                    'mechanic': mechanic.employee_id if mechanic else 'UNASSIGNED',
                    'service_type': activity['service_type'],
                    'activity': activity['label'],
                    'start_date': start_date,
                    'odometer_reading': odometer_reading,
                    'labor_cost': labor_cost,
                    'parts_cost': parts_cost,
                    'other_charges': other_charges,
                    'total_cost': total_cost,
                })

            if completed_count + len(candidate_records) == 3:
                brought_up_codes.append(registration)

        if any(
            item['start_date'].date() >= REFERENCE_DATE
            or item['odometer_reading'] > next(
                vehicle.current_odometer
                for vehicle in vehicles
                if vehicle.registration_number == item['registration']
            )
            for item in created
        ):
            raise ValueError('Generated service dates or odometer readings failed safety validation.')

        session.flush()
        created_codes = {item['service_code'] for item in created}
        after_flush_snapshots = [
            _record_snapshot(record)
            for record in ServiceRecord.query.order_by(
                ServiceRecord.start_date,
                ServiceRecord.service_code,
            ).all()
            if record.service_code not in created_codes
        ]
        if Counter(after_flush_snapshots) != Counter(original_snapshots):
            raise RuntimeError('The seed operation changed an existing service record.')
        if dry_run:
            session.rollback()
            inserted_count = 0
        else:
            session.commit()
            inserted_count = len(created)
    except Exception:
        session.rollback()
        raise

    return {
        'dry_run': dry_run,
        'existing_total': existing_total,
        'inserted_count': inserted_count,
        'planned_count': len(created),
        'skipped_vehicles': skipped_vehicle_codes,
        'brought_up_to_three': brought_up_codes,
        'skipped_existing_codes': skipped_existing_codes,
        'generated_by_vehicle': dict(generated_by_vehicle),
        'generated_by_center': dict(generated_by_center),
        'generated_by_mechanic': dict(generated_by_mechanic),
        'synthetic_labor_cost': synthetic_labor_cost,
        'synthetic_parts_cost': synthetic_parts_cost,
        'synthetic_other_cost': synthetic_other_cost,
        'synthetic_total_cost': (
            synthetic_labor_cost + synthetic_parts_cost + synthetic_other_cost
        ),
        'created': created,
        'warnings': sorted(warnings),
    }


def _print_summary(result):
    print(f"Total existing service records: {result['existing_total']}")
    print(f"Total new service records inserted: {result['inserted_count']}")
    if result['dry_run']:
        print(f"New service records planned (dry run): {result['planned_count']}")
        print(
            f"Vehicles that would be brought up to 3 records: "
            f"{len(result['brought_up_to_three'])}"
        )
    else:
        print(f"Vehicles brought up to 3 records: {len(result['brought_up_to_three'])}")
    print(
        f"Vehicles skipped with 3 or more completed records: "
        f"{len(result['skipped_vehicles'])}"
    )
    print(
        f"Records skipped because service codes already exist: "
        f"{result['skipped_existing_codes']}"
    )
    print(f"Total synthetic labor cost: INR {result['synthetic_labor_cost']:.2f}")
    print(f"Total synthetic parts cost estimate: INR {result['synthetic_parts_cost']:.2f}")
    print(f"Total synthetic other cost: INR {result['synthetic_other_cost']:.2f}")
    print(f"Total synthetic maintenance cost: INR {result['synthetic_total_cost']:.2f}")

    print('\nSynthetic records per vehicle registration:')
    for registration, count in sorted(result['generated_by_vehicle'].items()):
        print(f'  {registration}: {count}')

    print('\nSynthetic records per service center:')
    for center, count in sorted(result['generated_by_center'].items()):
        print(f'  {center}: {count}')

    print('\nSynthetic records per mechanic:')
    for mechanic, count in sorted(result['generated_by_mechanic'].items()):
        print(f'  {mechanic}: {count}')

    if result['created']:
        print('\nRecords inserted or planned:')
        for record in result['created']:
            print(
                f"  {record['service_code']} | {record['registration']} | "
                f"{record['start_date'].date()} | {record['activity']} | "
                f"{record['service_type']} | {record['service_center']} | "
                f"{record['mechanic']} | odometer {record['odometer_reading']} | "
                f"INR {record['total_cost']:.2f}"
            )

    print('\nData quality warnings:')
    if result['warnings']:
        for warning in result['warnings']:
            print(f'  - {warning}')
    else:
        print('  None')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='validate and report planned service records without committing them',
    )
    args = parser.parse_args(argv)

    app = create_app()
    with app.app_context():
        result = seed_synthetic_service_history(dry_run=args.dry_run)
        _print_summary(result)


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print(f'Could not seed synthetic service history: {error}', file=sys.stderr)
        raise SystemExit(1) from error
