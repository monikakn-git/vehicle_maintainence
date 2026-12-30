"""Flask application factory."""
import os
from flask import Flask, jsonify
from dotenv import load_dotenv

load_dotenv()

from app.extensions import db, migrate, jwt, cors, limiter
from app.config import config


def create_app(config_name=None):
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'development')

    if config_name == 'production' and not all((
        os.environ.get('SECRET_KEY'), os.environ.get('JWT_SECRET_KEY')
    )):
        raise RuntimeError('SECRET_KEY and JWT_SECRET_KEY must be configured in production.')

    app = Flask(__name__)
    app.config.from_object(config.get(config_name, config['default']))
    app.config['ENVIRONMENT'] = config_name

    # Ensure upload folder exists
    upload_folder = app.config.get('UPLOAD_FOLDER', 'uploads')
    os.makedirs(upload_folder, exist_ok=True)

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    limiter.init_app(app)
    if app.config.get('TESTING') or not app.config.get('RATELIMIT_ENABLED', True):
        limiter.enabled = False
    cors.init_app(app, resources={
        r"/api/*": {
            "origins": [app.config.get('FRONTEND_URL', 'http://localhost:5173'),
                        "http://localhost:3000"],
            "methods": ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization"],
            "supports_credentials": True,
        }
    })

    # JWT error handlers
    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return jsonify({'error': 'Token has expired', 'code': 'TOKEN_EXPIRED'}), 401

    @jwt.invalid_token_loader
    def invalid_token_callback(error):
        return jsonify({'error': 'Invalid token', 'code': 'INVALID_TOKEN'}), 401

    @jwt.unauthorized_loader
    def missing_token_callback(error):
        return jsonify({'error': 'Authentication required', 'code': 'AUTH_REQUIRED'}), 401

    # Import models (ensure they're registered with SQLAlchemy)
    with app.app_context():
        from app.models import (
            User, Owner, Vehicle, ServiceCenter, Mechanic,
            Component, SparePart, ServiceRecord, MaintenanceRecord,
            PartReplacement, VehicleUsage, MaintenanceSchedule,
            FailurePrediction, InspectionOutcome, Supplier,
            PartInventory, StockMovement, VehicleDocument, Alert,
            AuditLog, WorkloadSummary, AssistantChatTurn
        )

    # Register blueprints
    from app.routes.auth import auth_bp
    from app.routes.dashboard import dashboard_bp
    from app.routes.vehicles import vehicles_bp
    from app.routes.owners import owners_bp
    from app.routes.service_records import service_records_bp
    from app.routes.maintenance import maintenance_bp
    from app.routes.predictions import predictions_bp
    from app.routes.maintenance_assistant import assistant_bp
    from app.routes.components import components_bp
    from app.routes.spare_parts import spare_parts_bp
    from app.routes.service_centers import service_centers_bp
    from app.routes.mechanics import mechanics_bp
    from app.routes.inventory import inventory_bp
    from app.routes.suppliers import suppliers_bp
    from app.routes.documents import documents_bp
    from app.routes.alerts import alerts_bp
    from app.routes.reports import reports_bp
    from app.routes.users import users_bp
    from app.routes.audit import audit_bp
    from app.routes.usage import usage_bp

    app.register_blueprint(auth_bp, url_prefix='/api/v1/auth')
    app.register_blueprint(dashboard_bp, url_prefix='/api/v1/dashboard')
    app.register_blueprint(vehicles_bp, url_prefix='/api/v1/vehicles')
    app.register_blueprint(owners_bp, url_prefix='/api/v1/owners')
    app.register_blueprint(service_records_bp, url_prefix='/api/v1/service-records')
    app.register_blueprint(maintenance_bp, url_prefix='/api/v1/maintenance')
    app.register_blueprint(predictions_bp, url_prefix='/api/v1/predictions')
    app.register_blueprint(assistant_bp, url_prefix='/api/v1/maintenance-assistant')
    app.register_blueprint(components_bp, url_prefix='/api/v1/components')
    app.register_blueprint(spare_parts_bp, url_prefix='/api/v1/spare-parts')
    app.register_blueprint(service_centers_bp, url_prefix='/api/v1/service-centers')
    app.register_blueprint(mechanics_bp, url_prefix='/api/v1/mechanics')
    app.register_blueprint(inventory_bp, url_prefix='/api/v1/inventory')
    app.register_blueprint(suppliers_bp, url_prefix='/api/v1/suppliers')
    app.register_blueprint(documents_bp, url_prefix='/api/v1/documents')
    app.register_blueprint(alerts_bp, url_prefix='/api/v1/alerts')
    app.register_blueprint(reports_bp, url_prefix='/api/v1/reports')
    app.register_blueprint(users_bp, url_prefix='/api/v1/users')
    app.register_blueprint(audit_bp, url_prefix='/api/v1/audit-logs')
    app.register_blueprint(usage_bp, url_prefix='/api/v1/usage')

    # Health endpoint
    @app.route('/api/v1/health')
    def health():
        try:
            db.session.execute(db.text('SELECT 1'))
        except Exception:
            app.logger.exception('Health check database query failed')
            return jsonify({
                'status': 'error',
                'database': 'unavailable',
                'version': '1.0.0',
                'app': 'VEHIX API',
            }), 503
        return jsonify({
            'status': 'ok',
            'database': 'ok',
            'version': '1.0.0',
            'app': 'VEHIX API',
        })

    # Global error handlers
    @app.errorhandler(404)
    def not_found(e):
        return jsonify({'error': 'Resource not found'}), 404

    @app.errorhandler(405)
    def method_not_allowed(e):
        return jsonify({'error': 'Method not allowed'}), 405

    @app.errorhandler(500)
    def internal_error(e):
        db.session.rollback()
        return jsonify({'error': 'Internal server error'}), 500

    @app.errorhandler(413)
    def too_large(e):
        return jsonify({'error': 'File too large. Maximum size is 16MB'}), 413

    return app
