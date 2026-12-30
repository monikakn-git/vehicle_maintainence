import os
from datetime import timedelta


class Config:
    """Base configuration."""
    SECRET_KEY = os.environ.get('SECRET_KEY') or os.urandom(32).hex()
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY') or os.urandom(32).hex()
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=8)
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=30)

    # Database
    DB_HOST = os.environ.get('DB_HOST', 'localhost')
    DB_PORT = os.environ.get('DB_PORT', '3306')
    DB_USER = os.environ.get('DB_USER', 'vehix')
    DB_PASSWORD = os.environ.get('DB_PASSWORD', '')
    DB_NAME = os.environ.get('DB_NAME', 'vehix')
    MODEL_ARTIFACT_PATH = os.environ.get(
        'VEHIX_MODEL_PATH',
        os.path.join(os.path.dirname(os.path.dirname(__file__)), 'instance', 'failure_risk_model.joblib'),
    )
    USE_SQLITE = os.environ.get('USE_SQLITE', 'true').lower() in ('true', '1', 'yes')
    DATABASE_URL = os.environ.get('DATABASE_URL')

    if DATABASE_URL:
        SQLALCHEMY_DATABASE_URI = DATABASE_URL
    elif USE_SQLITE:
        basedir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{os.path.join(basedir, 'vehix.db').replace('\\', '/')}"
    else:
        SQLALCHEMY_DATABASE_URI = (
            f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
            "?charset=utf8mb4"
        )

    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = (
        {} if 'sqlite' in SQLALCHEMY_DATABASE_URI else {
            'pool_recycle': 280,
            'pool_pre_ping': True,
            'pool_size': 10,
            'max_overflow': 20,
        }
    )

    # File uploads
    UPLOAD_FOLDER = os.path.abspath(os.environ.get(
        'UPLOAD_FOLDER', os.path.join(os.path.dirname(__file__), '..', 'uploads')
    ))
    MAX_CONTENT_LENGTH = int(os.environ.get('MAX_CONTENT_LENGTH', 16 * 1024 * 1024))
    ALLOWED_EXTENSIONS = {
        'pdf', 'png', 'jpg', 'jpeg', 'gif', 'webp',
        'doc', 'docx', 'xls', 'xlsx', 'csv', 'txt'
    }

    # CORS
    FRONTEND_URL = os.environ.get('FRONTEND_URL', 'http://localhost:5173')

    # Demo mode
    DEMO_MODE = os.environ.get('DEMO_MODE', 'false').lower() == 'true'

    # Optional hosted assistant provider
    OPENROUTER_API_KEY = os.environ.get('OPENROUTER_API_KEY', '').strip()
    OPENROUTER_MODEL = os.environ.get('OPENROUTER_MODEL', 'openrouter/auto').strip()
    OPENROUTER_TIMEOUT_SECONDS = int(os.environ.get('OPENROUTER_TIMEOUT_SECONDS', '40'))


class DevelopmentConfig(Config):
    DEBUG = True
    TESTING = False


class TestingConfig(Config):
    TESTING = True
    DEBUG = True
    RATELIMIT_ENABLED = False
    DB_NAME = 'vehix_test'
    if Config.USE_SQLITE:
        SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    else:
        SQLALCHEMY_DATABASE_URI = (
            f"mysql+pymysql://{Config.DB_USER}:{Config.DB_PASSWORD}"
            f"@{Config.DB_HOST}:{Config.DB_PORT}/vehix_test?charset=utf8mb4"
        )
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=60)
    WTF_CSRF_ENABLED = False


class ProductionConfig(Config):
    DEBUG = False
    TESTING = False


config = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig,
}
