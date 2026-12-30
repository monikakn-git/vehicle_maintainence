"""Authentication routes."""
from datetime import datetime, timezone
import re
from flask import Blueprint, request, jsonify
from flask_jwt_extended import (
    create_access_token, create_refresh_token,
    jwt_required, get_jwt_identity
)
from email_validator import EmailNotValidError, validate_email
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash, check_password_hash
from app.extensions import db, limiter
from app.models import Owner, User
from app.auth import get_current_user, log_action

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/register', methods=['POST'])
@limiter.limit('5 per hour')
def register():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({'error': 'A JSON request body is required.'}), 400

    fields = ('username', 'email', 'full_name', 'password')
    if any(not isinstance(data.get(field), str) or not data[field].strip() for field in fields):
        return jsonify({'error': 'Username, email, full name, and password are required.'}), 400

    username = data['username'].strip()
    full_name = data['full_name'].strip()
    password = data['password']
    if not re.fullmatch(r'[A-Za-z0-9._-]{3,80}', username):
        return jsonify({'error': 'Username must be 3–80 characters using letters, numbers, dots, underscores, or hyphens.'}), 400
    if len(full_name) > 150:
        return jsonify({'error': 'Full name must be 150 characters or fewer.'}), 400
    if len(password) < 8 or len(password) > 128:
        return jsonify({'error': 'Password must be between 8 and 128 characters.'}), 400

    try:
        email = validate_email(data['email'].strip(), check_deliverability=False).normalized
    except EmailNotValidError:
        return jsonify({'error': 'Enter a valid email address.'}), 400
    if len(email) > 120:
        return jsonify({'error': 'Email address must be 120 characters or fewer.'}), 400

    phone = data.get('phone')
    if phone is not None and (not isinstance(phone, str) or len(phone.strip()) > 20):
        return jsonify({'error': 'Phone number must be 20 characters or fewer.'}), 400
    phone = phone.strip() if phone and phone.strip() else None

    existing = User.query.filter(
        (User.username == username) | (User.email == email)
    ).first()
    if existing:
        return jsonify({'error': 'Username or email is already in use.'}), 409

    user = User(
        username=username,
        email=email,
        password_hash=generate_password_hash(password),
        full_name=full_name,
        role='VEHICLE_OWNER',
        phone=phone,
        is_active=True,
    )
    try:
        db.session.add(user)
        db.session.flush()
        db.session.add(Owner(
            user_id=user.id,
            name=full_name,
            email=email,
            phone=phone,
            owner_type='INDIVIDUAL',
        ))
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({'error': 'Username or email is already in use.'}), 409

    return jsonify({
        'access_token': create_access_token(identity=str(user.id)),
        'refresh_token': create_refresh_token(identity=str(user.id)),
        'user': user.to_dict(),
    }), 201


@auth_bp.route('/login', methods=['POST'])
@limiter.limit("10 per minute")
def login():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'No data provided'}), 400

    username = data.get('username', '').strip()
    password = data.get('password', '')
    requested_role = data.get('role')

    if not username or not password:
        return jsonify({'error': 'Username and password are required'}), 400

    user = User.query.filter(
        (User.username == username) | (User.email == username)
    ).first()

    if not user or not check_password_hash(user.password_hash, password):
        return jsonify({'error': 'Invalid credentials'}), 401

    if requested_role and user.role != requested_role:
        return jsonify({'error': 'The selected role does not match this account.'}), 403

    if not user.is_active:
        return jsonify({'error': 'Account is inactive. Contact administrator.'}), 403

    # Update last login
    user.last_login = datetime.now(timezone.utc).replace(tzinfo=None)
    db.session.commit()

    access_token = create_access_token(identity=str(user.id))
    refresh_token = create_refresh_token(identity=str(user.id))

    log_action('LOGIN', 'USER', user.id, f'User {user.username} logged in')
    try:
        db.session.commit()
    except Exception:
        pass

    return jsonify({
        'access_token': access_token,
        'refresh_token': refresh_token,
        'user': user.to_dict(),
    }), 200


@auth_bp.route('/refresh', methods=['POST'])
@jwt_required(refresh=True)
def refresh():
    user_id = get_jwt_identity()
    user = User.query.filter_by(id=user_id, is_active=True).first()
    if not user:
        return jsonify({'error': 'User not found'}), 401
    access_token = create_access_token(identity=str(user.id))
    return jsonify({'access_token': access_token}), 200


@auth_bp.route('/me', methods=['GET'])
@jwt_required()
def get_me():
    user = get_current_user()
    if not user:
        return jsonify({'error': 'User not found'}), 404
    return jsonify(user.to_dict()), 200


@auth_bp.route('/me', methods=['PUT'])
@jwt_required()
def update_me():
    user = get_current_user()
    if not user:
        return jsonify({'error': 'User not found'}), 404

    data = request.get_json()
    if not data:
        return jsonify({'error': 'No data provided'}), 400

    if 'full_name' in data:
        user.full_name = data['full_name'].strip()[:150]
    if 'phone' in data:
        user.phone = data['phone'][:20] if data['phone'] else None
    if 'email' in data:
        existing = User.query.filter(User.email == data['email'], User.id != user.id).first()
        if existing:
            return jsonify({'error': 'Email already in use'}), 409
        user.email = data['email']

    if 'current_password' in data and 'new_password' in data:
        if not check_password_hash(user.password_hash, data['current_password']):
            return jsonify({'error': 'Current password is incorrect'}), 400
        if len(data['new_password']) < 8:
            return jsonify({'error': 'New password must be at least 8 characters'}), 400
        user.password_hash = generate_password_hash(data['new_password'])

    try:
        db.session.commit()
        return jsonify(user.to_dict()), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@auth_bp.route('/logout', methods=['POST'])
@jwt_required()
def logout():
    user = get_current_user()
    if user:
        log_action('LOGOUT', 'USER', user.id, f'User {user.username} logged out')
        try:
            db.session.commit()
        except Exception:
            pass
    return jsonify({'message': 'Logged out successfully'}), 200
