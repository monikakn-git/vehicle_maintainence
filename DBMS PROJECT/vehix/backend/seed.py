"""Initialize the VEHIX schema and an empty component reference catalog."""
import sys

from app.extensions import db
from app.models import Component

COMPONENT_CATEGORIES = (
    ('Engine', 'ENGINE'),
    ('Transmission', 'TRANSMISSION'),
    ('Brakes', 'BRAKES'),
    ('Electrical', 'ELECTRICAL'),
    ('Suspension', 'SUSPENSION'),
    ('Cooling', 'COOLING'),
    ('Exhaust', 'EXHAUST'),
    ('Fuel system', 'FUEL'),
    ('Steering', 'STEERING'),
    ('Body', 'BODY'),
    ('Tyres', 'TYRES'),
    ('Other', 'OTHER'),
)


def run_seed(force=False):
    """Create tables and reference categories without inserting demo records."""
    if force:
        raise ValueError('Destructive demo reset is disabled; database records are preserved.')

    db.create_all()
    if Component.query.count() == 0:
        db.session.add_all([
            Component(
                name=f'{name} system',
                category=category,
                criticality='MEDIUM',
                is_active=True,
            )
            for name, category in COMPONENT_CATEGORIES
        ])
        db.session.commit()

    return {
        'demo_records_created': 0,
        'component_count': Component.query.count(),
    }


if __name__ == '__main__':
    from app import create_app

    if '--reset' in sys.argv or '--force' in sys.argv:
        raise SystemExit('Destructive demo reset is disabled.')
    app = create_app()
    with app.app_context():
        result = run_seed()
        print(f"Database initialized; {result['demo_records_created']} demo records created.")
