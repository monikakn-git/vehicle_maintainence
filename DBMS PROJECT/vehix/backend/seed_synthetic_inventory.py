"""Seed synthetic opening inventory and matching stock receipts."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime
import re
import sys

from app import create_app
from app.extensions import db
from app.models import (
    Component,
    PartInventory,
    PartReplacement,
    ServiceCenter,
    ServiceRecord,
    SparePart,
    StockMovement,
    Vehicle,
)


REFERENCE_DATE = datetime(2026, 12, 8, 9, 0)
SERVICE_CENTER_CODES = ('DEMO01', 'SC001', 'SC002', 'SC003', 'SC004')
OPENING_REFERENCE_TYPE = 'SYNTHETIC_OPENING_BALANCE'
SEED_PERFORMED_BY = 'VEHIX Synthetic Seed'
BASE_QUANTITY_BY_CATEGORY = {
    'FILTERS': 8,
    'BRAKES': 6,
    'TYRES': 5,
    'ELECTRICAL': 5,
    'SUSPENSION': 4,
    'COOLING': 4,
    'STEERING': 4,
    'TRANSMISSION': 3,
    'ENGINE': 5,
    'FUEL': 5,
    'EXHAUST': 3,
    'BODY': 3,
    'BELTS': 5,
    'FLUIDS': 5,
    'OTHER': 4,
}


def _compatibility_tags(part, vehicle_types, fuel_types):
    raw_compatibility = (part.compatible_vehicles or '').strip()
    if not raw_compatibility:
        return None, f'{part.part_number}: no compatible vehicle metadata.'

    vehicle_tags = set()
    fuel_tags = set()
    unknown_tags = []
    for token in re.split(r'[,;]', raw_compatibility):
        value = token.strip().upper()
        if not value:
            continue
        if value.startswith('FUEL:'):
            fuel = value.split(':', 1)[1]
            if fuel in fuel_types:
                fuel_tags.add(fuel)
            else:
                unknown_tags.append(value)
        elif value in vehicle_types:
            vehicle_tags.add(value)
        else:
            unknown_tags.append(value)

    if unknown_tags:
        return None, (
            f'{part.part_number}: unsupported or unrecognized compatibility value(s): '
            + ', '.join(sorted(unknown_tags))
            + '.'
        )
    if not vehicle_tags and not fuel_tags:
        return None, f'{part.part_number}: no usable vehicle compatibility tags.'
    return (vehicle_tags, fuel_tags), None


def _component_names_for_part(part, active_components):
    values = [
        value.strip()
        for value in (part.compatible_components or '').split(',')
        if value.strip()
    ]
    if not values:
        return None

    active_names = {component.name.casefold() for component in active_components}
    if any(value.casefold() not in active_names for value in values):
        return None
    return values


def _matching_center_vehicles(tags, center_vehicles):
    vehicle_tags, fuel_tags = tags
    matched = set()
    for registration, vehicle_type, fuel_type in center_vehicles:
        type_matches = not vehicle_tags or vehicle_type in vehicle_tags
        fuel_matches = not fuel_tags or fuel_type in fuel_tags
        if type_matches and fuel_matches:
            matched.add(registration)
    return matched


def _quantity_for(part, demand_count):
    threshold_value = part.reorder_threshold
    threshold = max(int(5 if threshold_value is None else threshold_value), 0)
    base_quantity = BASE_QUANTITY_BY_CATEGORY.get(part.category, 4)
    demand_adjustment = min(demand_count, 4)
    return max(threshold + 2, base_quantity + demand_adjustment)


def _opening_reason(part_number, center_code):
    return (
        f'[SYNTHETIC] Opening balance seed for {part_number} at {center_code}; '
        'no supplier, invoice, or purchase order is represented.'
    )


def _inventory_snapshot(inventory):
    return (
        inventory.spare_part.part_number,
        inventory.location.code,
        inventory.quantity,
        inventory.reserved_quantity,
        inventory.bin_location,
        inventory.last_restocked,
        inventory.updated_at,
    )


def _movement_snapshot(movement):
    return (
        movement.spare_part.part_number,
        movement.service_center.code,
        movement.movement_type,
        movement.quantity,
        movement.unit_cost,
        movement.reference_id,
        movement.reference_type,
        movement.reason,
        movement.performed_by,
        movement.batch_number,
        movement.movement_date,
        movement.created_at,
    )


def _replacement_snapshot(replacement):
    return (
        replacement.vehicle.registration_number,
        replacement.component.name if replacement.component else None,
        replacement.spare_part.part_number,
        replacement.service_record.service_code if replacement.service_record else None,
        replacement.mechanic.employee_id if replacement.mechanic else None,
        replacement.replacement_date,
        replacement.odometer_reading,
        replacement.quantity,
        replacement.unit_cost,
        replacement.total_cost,
        replacement.reason,
        replacement.warranty_months,
        replacement.warranty_expiry,
        replacement.notes,
        replacement.created_at,
    )


def _part_snapshot(part):
    return (
        part.part_number,
        part.name,
        part.category,
        part.description,
        part.unit,
        part.unit_cost,
        part.reorder_threshold,
        part.compatible_components,
        part.compatible_vehicles,
        part.brand,
        part.is_active,
        part.created_at,
        part.updated_at,
    )


def _movement_net(movements):
    net = 0
    ambiguous = False
    for movement in movements:
        if movement.movement_type in ('RECEIVED', 'RETURNED'):
            net += movement.quantity
        elif movement.movement_type in ('ISSUED', 'DAMAGED'):
            net -= movement.quantity
        elif movement.movement_type == 'ADJUSTED':
            net += movement.quantity
        elif movement.movement_type == 'TRANSFERRED':
            ambiguous = True
        else:
            ambiguous = True
    return net, ambiguous


def _check_stock_balances(inventory_rows, movements):
    inventory_by_pair = {}
    duplicate_inventory_pairs = []
    for inventory in inventory_rows:
        pair = (inventory.spare_part.part_number, inventory.location.code)
        if pair in inventory_by_pair:
            duplicate_inventory_pairs.append(pair)
        inventory_by_pair[pair] = inventory

    movements_by_pair = defaultdict(list)
    for movement in movements:
        pair = (movement.spare_part.part_number, movement.service_center.code)
        movements_by_pair[pair].append(movement)

    mismatches = []
    ambiguous_pairs = []
    all_pairs = set(inventory_by_pair) | set(movements_by_pair)
    for pair in sorted(all_pairs):
        inventory = inventory_by_pair.get(pair)
        net, ambiguous = _movement_net(movements_by_pair.get(pair, ()))
        if ambiguous:
            ambiguous_pairs.append(pair)
        if inventory is None:
            mismatches.append((pair, 'movement exists without inventory row', net, None))
        elif inventory.quantity != net and not ambiguous:
            mismatches.append((pair, 'inventory quantity differs from movement balance', net, inventory.quantity))
        elif inventory.quantity < 0:
            mismatches.append((pair, 'negative inventory quantity', net, inventory.quantity))
        elif (inventory.reserved_quantity or 0) < 0:
            mismatches.append((pair, 'negative reserved quantity', net, inventory.quantity))
        elif (inventory.reserved_quantity or 0) > inventory.quantity:
            mismatches.append((pair, 'reserved quantity exceeds on-hand quantity', net, inventory.quantity))

    for pair, inventory in inventory_by_pair.items():
        if pair not in movements_by_pair:
            mismatches.append((pair, 'inventory row has no stock movement history', 0, inventory.quantity))

    duplicate_seed_movements = []
    for pair, pair_movements in movements_by_pair.items():
        opening_count = sum(
            movement.movement_type == 'RECEIVED'
            and movement.reference_type == OPENING_REFERENCE_TYPE
            and movement.reason == _opening_reason(*pair)
            for movement in pair_movements
        )
        if opening_count > 1:
            duplicate_seed_movements.append((pair, opening_count))

    return {
        'inventory_by_pair': inventory_by_pair,
        'movements_by_pair': movements_by_pair,
        'mismatches': mismatches,
        'ambiguous_pairs': ambiguous_pairs,
        'duplicate_inventory_pairs': duplicate_inventory_pairs,
        'duplicate_seed_movements': duplicate_seed_movements,
    }


def seed_synthetic_inventory(dry_run=False):
    """Create missing compatible inventory rows with matching opening receipts."""
    session = db.session
    warnings = set()
    skipped = []
    planned = []

    try:
        session.begin()
        centers = ServiceCenter.query.filter(
            ServiceCenter.code.in_(SERVICE_CENTER_CODES)
        ).order_by(ServiceCenter.code).all()
        centers_by_code = {
            center.code: center for center in centers if center.is_active
        }
        missing_centers = set(SERVICE_CENTER_CODES) - set(centers_by_code)
        if missing_centers:
            warnings.add(
                'Requested service-center codes missing or inactive: '
                + ', '.join(sorted(missing_centers))
                + '.'
            )

        parts = SparePart.query.order_by(SparePart.part_number).all()
        active_parts = [part for part in parts if part.is_active]
        inactive_part_count = len(parts) - len(active_parts)
        if inactive_part_count:
            warnings.add(
                f'{inactive_part_count} inactive spare part(s) were excluded from stock generation.'
            )

        active_components = Component.query.filter_by(is_active=True).all()
        vehicle_types = set(Vehicle.__table__.c.vehicle_type.type.enums)
        fuel_types = set(Vehicle.__table__.c.fuel_type.type.enums)

        center_vehicles = defaultdict(set)
        for vehicle in Vehicle.query.all():
            center = vehicle.service_center
            if center and center.is_active and center.code in centers_by_code:
                center_vehicles[center.code].add(
                    (vehicle.registration_number, vehicle.vehicle_type, vehicle.fuel_type)
                )
        for service_record in ServiceRecord.query.all():
            center = service_record.service_center
            vehicle = service_record.vehicle
            if center and vehicle and center.is_active and center.code in centers_by_code:
                center_vehicles[center.code].add(
                    (vehicle.registration_number, vehicle.vehicle_type, vehicle.fuel_type)
                )

        inventory_rows = PartInventory.query.all()
        existing_movements = StockMovement.query.all()
        existing_replacements = PartReplacement.query.all()
        existing_inventory_pairs = {
            (row.spare_part.part_number, row.location.code): row
            for row in inventory_rows
        }
        movements_by_pair = defaultdict(list)
        for movement in existing_movements:
            movements_by_pair[
                (movement.spare_part.part_number, movement.service_center.code)
            ].append(movement)

        existing_inventory_snapshots = Counter(
            _inventory_snapshot(row) for row in inventory_rows
        )
        existing_movement_snapshots = Counter(
            _movement_snapshot(movement) for movement in existing_movements
        )
        existing_replacement_snapshots = Counter(
            _replacement_snapshot(replacement) for replacement in existing_replacements
        )
        existing_part_snapshots = Counter(_part_snapshot(part) for part in parts)

        for part in active_parts:
            part_components = _component_names_for_part(part, active_components)
            if not part_components:
                skipped.append({
                    'part_number': part.part_number,
                    'center': '*',
                    'reason': 'compatible component is missing or inactive',
                })
                continue

            tags, tag_warning = _compatibility_tags(part, vehicle_types, fuel_types)
            if tag_warning:
                warnings.add(tag_warning)
                skipped.append({
                    'part_number': part.part_number,
                    'center': '*',
                    'reason': 'compatibility metadata is missing or invalid',
                })
                continue

            for center_code, center in sorted(centers_by_code.items()):
                matching_vehicles = _matching_center_vehicles(
                    tags,
                    center_vehicles.get(center_code, set()),
                )
                if not matching_vehicles:
                    skipped.append({
                        'part_number': part.part_number,
                        'center': center_code,
                        'reason': 'no compatible vehicle in assigned or existing service history',
                    })
                    continue

                pair = (part.part_number, center_code)
                existing_inventory = existing_inventory_pairs.get(pair)
                prior_movements = movements_by_pair.get(pair, [])
                if existing_inventory or prior_movements:
                    if existing_inventory and prior_movements:
                        reason = 'existing inventory and movement history preserved'
                    elif existing_inventory:
                        reason = 'existing inventory row preserved; no opening receipt added'
                    else:
                        reason = 'existing movements without inventory row preserved'
                    skipped.append({
                        'part_number': part.part_number,
                        'center': center_code,
                        'reason': reason,
                    })
                    if bool(existing_inventory) != bool(prior_movements):
                        warnings.add(
                            f'{part.part_number} at {center_code}: existing inventory and movement '
                            'records do not reconcile; no changes made.'
                        )
                    continue

                quantity = _quantity_for(part, len(matching_vehicles))
                threshold = 5 if part.reorder_threshold is None else part.reorder_threshold
                if quantity <= threshold:
                    raise ValueError(
                        f'{part.part_number} at {center_code}: planned stock does not exceed reorder threshold.'
                    )

                reason = _opening_reason(part.part_number, center_code)
                inventory = PartInventory(
                    spare_part=part,
                    location=center,
                    quantity=quantity,
                    reserved_quantity=0,
                    bin_location=None,
                    last_restocked=REFERENCE_DATE,
                )
                movement = StockMovement(
                    spare_part=part,
                    service_center=center,
                    movement_type='RECEIVED',
                    quantity=quantity,
                    unit_cost=part.unit_cost,
                    reference_id=None,
                    reference_type=OPENING_REFERENCE_TYPE,
                    reason=reason,
                    performed_by=SEED_PERFORMED_BY,
                    batch_number=None,
                    movement_date=REFERENCE_DATE,
                )
                session.add(inventory)
                session.add(movement)
                planned.append({
                    'part_number': part.part_number,
                    'part_name': part.name,
                    'category': part.category,
                    'center': center_code,
                    'quantity': quantity,
                    'available_quantity': quantity,
                    'reorder_threshold': threshold,
                    'unit_cost': part.unit_cost,
                    'total_value': part.unit_cost * quantity,
                    'movement_type': movement.movement_type,
                    'movement_date': REFERENCE_DATE,
                })

        session.flush()
        all_inventory = PartInventory.query.all()
        all_movements = StockMovement.query.all()
        reconciliation = _check_stock_balances(all_inventory, all_movements)
        planned_pairs = {(item['part_number'], item['center']) for item in planned}
        inventory_summary = []
        for inventory in all_inventory:
            part = inventory.spare_part
            available_quantity = inventory.quantity - (inventory.reserved_quantity or 0)
            inventory_summary.append({
                'part_number': part.part_number,
                'part_name': part.name,
                'category': part.category,
                'center': inventory.location.code,
                'quantity': inventory.quantity,
                'available_quantity': available_quantity,
                'reorder_threshold': (
                    5 if part.reorder_threshold is None else part.reorder_threshold
                ),
                'unit_cost': part.unit_cost,
                'synthetic_created': (part.part_number, inventory.location.code) in planned_pairs,
            })
        if reconciliation['duplicate_inventory_pairs']:
            warnings.add(
                'Duplicate inventory part/center pairs detected: '
                + ', '.join(
                    f'{part_number}@{center_code}'
                    for part_number, center_code in reconciliation['duplicate_inventory_pairs']
                )
            )
        if reconciliation['duplicate_seed_movements']:
            warnings.add(
                'Duplicate synthetic opening movements detected: '
                + ', '.join(
                    f'{pair[0]}@{pair[1]} ({count})'
                    for pair, count in reconciliation['duplicate_seed_movements']
                )
            )
        for pair in reconciliation['ambiguous_pairs']:
            warnings.add(
                f'{pair[0]} at {pair[1]} has a TRANSFERRED or unsupported movement; '
                'its net balance cannot be inferred safely.'
            )

        created_pairs = {(item['part_number'], item['center']) for item in planned}
        unchanged_inventory = Counter(
            _inventory_snapshot(row)
            for row in all_inventory
            if (row.spare_part.part_number, row.location.code) not in created_pairs
        )
        unchanged_movements = Counter(
            _movement_snapshot(movement)
            for movement in all_movements
            if (movement.spare_part.part_number, movement.service_center.code) not in created_pairs
        )
        if unchanged_inventory != existing_inventory_snapshots:
            raise RuntimeError('The seed operation changed an existing inventory record.')
        if unchanged_movements != existing_movement_snapshots:
            raise RuntimeError('The seed operation changed an existing stock movement.')
        if Counter(
            _replacement_snapshot(replacement)
            for replacement in PartReplacement.query.all()
        ) != existing_replacement_snapshots:
            raise RuntimeError('The seed operation changed an existing part replacement.')
        if Counter(_part_snapshot(part) for part in SparePart.query.all()) != existing_part_snapshots:
            raise RuntimeError('The seed operation changed an existing spare-part record.')

        if reconciliation['mismatches']:
            warnings.add(
                f'{len(reconciliation["mismatches"])} inventory/movement balance mismatch(es) detected.'
            )

        if dry_run:
            session.rollback()
            inserted_inventory_count = 0
            inserted_movement_count = 0
        else:
            session.commit()
            inserted_inventory_count = len(planned)
            inserted_movement_count = len(planned)
    except Exception:
        session.rollback()
        raise

    return {
        'dry_run': dry_run,
        'existing_inventory_count': len(inventory_rows),
        'existing_movement_count': len(existing_movements),
        'existing_replacement_count': len(existing_replacements),
        'inserted_inventory_count': inserted_inventory_count,
        'inserted_movement_count': inserted_movement_count,
        'planned': planned,
        'inventory_summary': inventory_summary,
        'skipped': skipped,
        'warnings': sorted(warnings),
        'reconciliation_mismatches': reconciliation['mismatches'],
        'duplicate_inventory_pairs': reconciliation['duplicate_inventory_pairs'],
        'duplicate_seed_movements': reconciliation['duplicate_seed_movements'],
    }


def _print_summary(result):
    print(f"Existing inventory records: {result['existing_inventory_count']}")
    print(f"Existing stock movements: {result['existing_movement_count']}")
    print(f"Existing part replacements preserved: {result['existing_replacement_count']}")
    print(f"Inventory records created: {result['inserted_inventory_count']}")
    print(f"Stock movements created: {result['inserted_movement_count']}")
    if result['dry_run']:
        print(f"Inventory records planned (dry run): {len(result['planned'])}")
        print(f"Stock movements planned (dry run): {len(result['planned'])}")

    print('\nInventory per part and center (part | center | quantity | available | reorder threshold | unit cost INR):')
    for item in result['inventory_summary']:
        print(
            f"  {item['part_number']} | {item['center']} | {item['quantity']} | "
            f"{item['available_quantity']} | {item['reorder_threshold']} | "
            f"INR {item['unit_cost']:.2f}"
            + (' | synthetic' if item['synthetic_created'] else '')
        )

    print(f"\nSkipped combinations: {len(result['skipped'])}")
    skipped_by_reason = Counter(item['reason'] for item in result['skipped'])
    for reason, count in sorted(skipped_by_reason.items()):
        print(f"  {reason}: {count}")
    for item in result['skipped']:
        print(f"  - {item['part_number']} @ {item['center']}: {item['reason']}")

    print('\nParts below or at reorder threshold:')
    low_stock = [
        item for item in result['inventory_summary']
        if item['available_quantity'] <= item['reorder_threshold']
    ]
    if low_stock:
        for item in low_stock:
            print(f"  {item['part_number']} @ {item['center']}: {item['available_quantity']}")
    else:
        print('  None in the planned synthetic stock.')

    print('\nInventory/movement reconciliation mismatches:')
    if result['reconciliation_mismatches']:
        for pair, reason, movement_balance, inventory_quantity in result['reconciliation_mismatches']:
            print(
                f'  {pair[0]} @ {pair[1]}: {reason}; '
                f'movement balance={movement_balance}, inventory={inventory_quantity}'
            )
    else:
        print('  None')

    print('\nDuplicate records:')
    if result['duplicate_inventory_pairs'] or result['duplicate_seed_movements']:
        for pair in result['duplicate_inventory_pairs']:
            print(f'  Duplicate inventory: {pair[0]} @ {pair[1]}')
        for pair, count in result['duplicate_seed_movements']:
            print(f'  Duplicate opening movements: {pair[0]} @ {pair[1]} ({count})')
    else:
        print('  None')

    print('\nWarnings:')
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
        help='validate and report planned inventory without committing it',
    )
    args = parser.parse_args(argv)

    app = create_app()
    with app.app_context():
        result = seed_synthetic_inventory(dry_run=args.dry_run)
        _print_summary(result)


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print(f'Could not seed synthetic inventory: {error}', file=sys.stderr)
        raise SystemExit(1) from error
