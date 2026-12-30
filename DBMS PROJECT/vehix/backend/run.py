"""VEHIX Backend Application Entrypoint."""
import os
from app import create_app
from app.extensions import db

app = create_app(os.environ.get('FLASK_ENV', 'development'))


@app.cli.command('init-db')
def init_db_command():
    """Create all database tables."""
    with app.app_context():
        db.create_all()
        print("All database tables created successfully.")


@app.cli.command('seed-db')
def seed_db_command():
    """Initialize the database and component reference catalog."""
    with app.app_context():
        from seed import run_seed
        run_seed()
        print("Database initialized successfully.")


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_DEBUG', '1') == '1'
    print(f"Starting VEHIX API Server on http://localhost:{port}")
    app.run(host='0.0.0.0', port=port, debug=debug)
