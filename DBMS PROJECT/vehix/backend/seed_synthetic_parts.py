"""Insert clearly labeled synthetic spare-part catalog rows."""
import argparse
from decimal import Decimal
import re
import sys

from app import create_app
from app.extensions import db
from app.models import Component, SparePart, Vehicle


PRESERVED_PART_NUMBERS = (
    'SYN-ENG-FLT-001',
    'SYN-ENG-AIR-001',
    'SYN-BRK-PAD-001',
)

PART_CATEGORIES = {
    'ENGINE',
    'TRANSMISSION',
    'BRAKES',
    'ELECTRICAL',
    'SUSPENSION',
    'COOLING',
    'EXHAUST',
    'FUEL',
    'STEERING',
    'BODY',
    'TYRES',
    'FILTERS',
    'FLUIDS',
    'BELTS',
    'OTHER',
}

SYNTHETIC_PARTS = (
    {
        'part_number': 'SYN-PAS-BRK-PAD-001',
        'name': 'Synthetic Passenger Vehicle Brake Pad Set',
        'category': 'BRAKES',
        'component_category': 'BRAKES',
        'unit': 'set',
        'unit_cost': Decimal('2450.00'),
        'reorder_threshold': 6,
        'compatible_vehicles': 'SEDAN,SUV,HATCHBACK',
        'description': '[SYNTHETIC] Generic sample front brake-pad set; confirm axle and exact model fitment.',
    },
    {
        'part_number': 'SYN-COM-BRK-LIN-001',
        'name': 'Synthetic Commercial Truck Brake Lining Set',
        'category': 'BRAKES',
        'component_category': 'BRAKES',
        'unit': 'set',
        'unit_cost': Decimal('4200.00'),
        'reorder_threshold': 4,
        'compatible_vehicles': 'TRUCK,PICKUP',
        'description': '[SYNTHETIC] Generic commercial brake-lining sample; verify axle and vehicle specification.',
    },
    {
        'part_number': 'SYN-PAS-BRK-DISC-001',
        'name': 'Synthetic Passenger Vehicle Brake Disc Pair',
        'category': 'BRAKES',
        'component_category': 'BRAKES',
        'unit': 'pair',
        'unit_cost': Decimal('3650.00'),
        'reorder_threshold': 4,
        'compatible_vehicles': 'SEDAN,SUV,HATCHBACK',
        'description': '[SYNTHETIC] Generic sample brake discs; check disc dimensions before installation.',
    },
    {
        'part_number': 'SYN-PAS-AIR-FLT-001',
        'name': 'Synthetic Passenger Vehicle Air Filter',
        'category': 'FILTERS',
        'component_category': 'ENGINE',
        'unit': 'piece',
        'unit_cost': Decimal('650.00'),
        'reorder_threshold': 8,
        'compatible_vehicles': 'SEDAN,SUV,HATCHBACK',
        'description': '[SYNTHETIC] Generic combustion-engine air-filter sample; not for electric powertrains.',
    },
    {
        'part_number': 'SYN-DIE-FUEL-FLT-001',
        'name': 'Synthetic Diesel Fuel Filter',
        'category': 'FILTERS',
        'component_category': 'FUEL',
        'unit': 'piece',
        'unit_cost': Decimal('890.00'),
        'reorder_threshold': 6,
        'compatible_vehicles': 'FUEL:DIESEL',
        'description': '[SYNTHETIC] Sample diesel fuel filter for verified diesel applications only.',
    },
    {
        'part_number': 'SYN-CNG-FUEL-FLT-001',
        'name': 'Synthetic CNG Fuel Filter Element',
        'category': 'FILTERS',
        'component_category': 'FUEL',
        'unit': 'piece',
        'unit_cost': Decimal('780.00'),
        'reorder_threshold': 6,
        'compatible_vehicles': 'FUEL:CNG',
        'description': '[SYNTHETIC] Sample CNG filter element for verified CNG systems only.',
    },
    {
        'part_number': 'SYN-HDV-OIL-FLT-001',
        'name': 'Synthetic Heavy-Duty Engine Oil Filter',
        'category': 'FILTERS',
        'component_category': 'ENGINE',
        'unit': 'piece',
        'unit_cost': Decimal('950.00'),
        'reorder_threshold': 6,
        'compatible_vehicles': 'TRUCK,PICKUP',
        'description': '[SYNTHETIC] Generic heavy-duty combustion-engine oil filter; never use for electric vehicles.',
    },
    {
        'part_number': 'SYN-MCY-BRK-SHOE-001',
        'name': 'Synthetic Motorcycle Brake Shoe Set',
        'category': 'BRAKES',
        'component_category': 'BRAKES',
        'unit': 'set',
        'unit_cost': Decimal('1100.00'),
        'reorder_threshold': 7,
        'compatible_vehicles': 'MOTORCYCLE',
        'description': '[SYNTHETIC] Generic motorcycle brake-shoe sample; confirm drum-brake fitment.',
    },
    {
        'part_number': 'SYN-MCY-TYRE-001',
        'name': 'Synthetic Motorcycle Road Tyre',
        'category': 'TYRES',
        'component_category': 'TYRES',
        'unit': 'piece',
        'unit_cost': Decimal('2400.00'),
        'reorder_threshold': 6,
        'compatible_vehicles': 'MOTORCYCLE',
        'description': '[SYNTHETIC] Generic motorcycle tyre sample; verify wheel size and load rating.',
    },
    {
        'part_number': 'SYN-COM-TYRE-001',
        'name': 'Synthetic Commercial Truck Tyre',
        'category': 'TYRES',
        'component_category': 'TYRES',
        'unit': 'piece',
        'unit_cost': Decimal('7500.00'),
        'reorder_threshold': 4,
        'compatible_vehicles': 'TRUCK,PICKUP',
        'description': '[SYNTHETIC] Generic commercial tyre sample; verify rim size and load index.',
    },
    {
        'part_number': 'SYN-VEH-AUX-BAT-001',
        'name': 'Synthetic 12V Auxiliary Battery',
        'category': 'ELECTRICAL',
        'component_category': 'ELECTRICAL',
        'unit': 'piece',
        'unit_cost': Decimal('5200.00'),
        'reorder_threshold': 5,
        'compatible_vehicles': 'SEDAN,SUV,HATCHBACK,TRUCK,PICKUP,MOTORCYCLE,COUPE',
        'description': '[SYNTHETIC] Generic 12V auxiliary-battery sample suitable for ICE or EV low-voltage systems; verify rating.',
    },
    {
        'part_number': 'SYN-VEH-LV-WIRE-001',
        'name': 'Synthetic Low-Voltage Wiring Repair Harness',
        'category': 'ELECTRICAL',
        'component_category': 'ELECTRICAL',
        'unit': 'kit',
        'unit_cost': Decimal('1850.00'),
        'reorder_threshold': 5,
        'compatible_vehicles': 'SEDAN,SUV,HATCHBACK,TRUCK,PICKUP,MOTORCYCLE,COUPE',
        'description': '[SYNTHETIC] Generic low-voltage wiring repair sample for ICE or EV accessories; excludes traction wiring.',
    },
    {
        'part_number': 'SYN-VEH-COOL-HOSE-001',
        'name': 'Synthetic Cooling System Hose Kit',
        'category': 'COOLING',
        'component_category': 'COOLING',
        'unit': 'kit',
        'unit_cost': Decimal('1250.00'),
        'reorder_threshold': 5,
        'compatible_vehicles': 'SEDAN,SUV,HATCHBACK,TRUCK,PICKUP',
        'description': '[SYNTHETIC] Generic cooling-hose sample; verify coolant circuit and connection sizes.',
    },
    {
        'part_number': 'SYN-PAS-SUS-STRUT-001',
        'name': 'Synthetic Passenger Vehicle Suspension Strut Pair',
        'category': 'SUSPENSION',
        'component_category': 'SUSPENSION',
        'unit': 'pair',
        'unit_cost': Decimal('4800.00'),
        'reorder_threshold': 4,
        'compatible_vehicles': 'SEDAN,SUV,HATCHBACK,COUPE',
        'description': '[SYNTHETIC] Generic passenger-vehicle strut sample; verify model-specific dimensions.',
    },
    {
        'part_number': 'SYN-VEH-STEER-TIE-001',
        'name': 'Synthetic Steering Tie-Rod End Pair',
        'category': 'STEERING',
        'component_category': 'STEERING',
        'unit': 'pair',
        'unit_cost': Decimal('1750.00'),
        'reorder_threshold': 5,
        'compatible_vehicles': 'SEDAN,SUV,HATCHBACK,TRUCK,PICKUP',
        'description': '[SYNTHETIC] Generic tie-rod end sample; verify thread, taper, and vehicle fitment.',
    },
    {
        'part_number': 'SYN-PUP-TRANS-CLUTCH-001',
        'name': 'Synthetic Manual Pickup Clutch Kit',
        'category': 'TRANSMISSION',
        'component_category': 'TRANSMISSION',
        'unit': 'kit',
        'unit_cost': Decimal('4800.00'),
        'reorder_threshold': 4,
        'compatible_vehicles': 'PICKUP',
        'description': '[SYNTHETIC] Generic manual-transmission clutch sample; confirm gearbox and engine fitment.',
    },
)


def _validate_catalog(component_by_category, vehicle_types, fuel_types):
    seen_numbers = set()
    for spec in SYNTHETIC_PARTS:
        part_number = spec['part_number']
        if part_number in seen_numbers:
            raise ValueError(f'Duplicate part number in seed catalog: {part_number}')
        seen_numbers.add(part_number)

        if spec['category'] not in PART_CATEGORIES:
            raise ValueError(f"Unsupported spare-part category: {spec['category']}")
        if spec['component_category'] not in component_by_category:
            raise ValueError(
                f"No active component found for category {spec['component_category']}."
            )
        if not spec['description'].startswith('[SYNTHETIC]'):
            raise ValueError(f'{part_number} is missing the synthetic description marker.')

        tokens = (
            token.strip()
            for token in re.split(r'[;,]', spec['compatible_vehicles'])
        )
        for token in tokens:
            if not token:
                continue
            if token.startswith('FUEL:'):
                fuel_type = token.split(':', 1)[1]
                if fuel_type not in fuel_types:
                    raise ValueError(
                        f'{part_number} references fuel type not present in the vehicle table: {fuel_type}'
                    )
            elif token not in vehicle_types:
                raise ValueError(
                    f'{part_number} references vehicle type not present in the vehicle table: {token}'
                )


def seed_synthetic_parts(dry_run=False):
    """Insert missing synthetic parts without modifying any existing part."""
    session = db.session
    inserted = []
    skipped = []
    preserved = []

    try:
        session.begin()
        active_components = (
            Component.query
            .filter_by(is_active=True)
            .order_by(Component.id.asc())
            .all()
        )
        component_by_category = {}
        for component in active_components:
            component_by_category.setdefault(component.category, component)

        vehicle_types = {
            value for (value,) in db.session.query(Vehicle.vehicle_type).distinct().all()
        }
        fuel_types = {
            value for (value,) in db.session.query(Vehicle.fuel_type).distinct().all()
        }
        _validate_catalog(component_by_category, vehicle_types, fuel_types)

        preserved = SparePart.query.filter(
            SparePart.part_number.in_(PRESERVED_PART_NUMBERS)
        ).all()
        preserved_numbers = {part.part_number for part in preserved}
        missing_preserved = set(PRESERVED_PART_NUMBERS) - preserved_numbers
        if missing_preserved:
            raise ValueError(
                'Expected existing spare parts were not found; no parts were inserted: '
                + ', '.join(sorted(missing_preserved))
            )

        for spec in SYNTHETIC_PARTS:
            existing = SparePart.query.filter_by(part_number=spec['part_number']).first()
            if existing:
                skipped.append({
                    'part_number': existing.part_number,
                    'name': existing.name,
                    'category': existing.category,
                    'component': existing.compatible_components or '-',
                    'unit_cost': existing.unit_cost,
                    'compatible_vehicles': existing.compatible_vehicles or '-',
                })
                continue

            component = component_by_category[spec['component_category']]
            part = SparePart(
                part_number=spec['part_number'],
                name=spec['name'],
                category=spec['category'],
                description=spec['description'],
                unit=spec['unit'],
                unit_cost=spec['unit_cost'],
                reorder_threshold=spec['reorder_threshold'],
                compatible_components=component.name,
                compatible_vehicles=spec['compatible_vehicles'],
                brand='VEHIX Synthetic',
                is_active=True,
            )
            session.add(part)
            inserted.append({
                'part_number': part.part_number,
                'name': part.name,
                'category': part.category,
                'component': component.name,
                'unit_cost': part.unit_cost,
                'compatible_vehicles': part.compatible_vehicles,
            })

        session.flush()
        if dry_run:
            session.rollback()
        else:
            session.commit()
    except Exception:
        session.rollback()
        raise

    return {
        'inserted': inserted,
        'skipped': skipped,
        'preserved': preserved,
        'dry_run': dry_run,
        'vehicle_count': Vehicle.query.count(),
    }


def _print_report(result):
    inserted_count = 0 if result['dry_run'] else len(result['inserted'])
    print(f"Registered vehicles found: {result['vehicle_count']}")
    print(f"New parts inserted: {inserted_count}")
    if result['dry_run']:
        print(f"New parts that would be inserted: {len(result['inserted'])}")
    print(f"Existing synthetic parts skipped: {len(result['skipped'])}")
    print(f"Original parts preserved unchanged: {len(result['preserved'])}")

    print('\nParts inserted or planned:')
    for part in result['inserted']:
        print(
            f"{part['part_number']} | {part['name']} | {part['category']} | "
            f"{part['component']} | INR {part['unit_cost']:.2f} | "
            f"{part['compatible_vehicles']}"
        )

    if result['skipped']:
        print('\nExisting synthetic parts skipped:')
        for part in result['skipped']:
            print(
                f"{part['part_number']} | {part['name']} | {part['category']} | "
                f"{part['component']} | INR {part['unit_cost']:.2f} | "
                f"{part['compatible_vehicles']}"
            )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='validate and report planned parts without committing them',
    )
    args = parser.parse_args(argv)

    app = create_app()
    with app.app_context():
        result = seed_synthetic_parts(dry_run=args.dry_run)
        _print_report(result)


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print(f'Could not seed synthetic spare parts: {error}', file=sys.stderr)
        raise SystemExit(1) from error
