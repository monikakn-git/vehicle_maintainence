"""Vehicle documents routes."""
import os
import uuid
from io import BytesIO
from datetime import datetime, date
from flask import Blueprint, request, jsonify, current_app, send_file, send_from_directory
from flask_jwt_extended import jwt_required, get_jwt_identity
from werkzeug.utils import secure_filename
from app.extensions import db
from app.models import VehicleDocument, Vehicle
from app.auth import can_access_vehicle, get_current_user, log_action, require_roles

documents_bp = Blueprint('documents', __name__)


def allowed_file(filename):
    ext = filename.rsplit('.', 1)[-1].lower() if '.' in filename else ''
    return ext in current_app.config.get('ALLOWED_EXTENSIONS', {'pdf', 'png', 'jpg', 'jpeg'})


@documents_bp.route('', methods=['GET'])
@jwt_required()
def list_documents():
    """List vehicle documents with filtering and pagination."""
    page = request.args.get('page', 1, type=int)
    per_page = min(request.args.get('per_page', 20, type=int), 100)
    vehicle_id = request.args.get('vehicle_id', type=int)
    doc_type = request.args.get('document_type')
    expiring_soon = request.args.get('expiring_soon')

    query = VehicleDocument.query.filter_by(is_active=True)

    user = get_current_user()
    if user and user.role == 'VEHICLE_OWNER':
        # Limit to vehicles owned by this user
        query = query.join(Vehicle).join(Vehicle.owner).filter_by(user_id=user.id)

    if vehicle_id:
        query = query.filter(VehicleDocument.vehicle_id == vehicle_id)
    if doc_type:
        query = query.filter(VehicleDocument.document_type == doc_type)
    if expiring_soon:
        today = date.today()
        from datetime import timedelta
        thirty_days = today + timedelta(days=30)
        query = query.filter(VehicleDocument.expiry_date >= today, VehicleDocument.expiry_date <= thirty_days)

    query = query.order_by(VehicleDocument.upload_date.desc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        'documents': [d.to_dict() for d in pagination.items],
        'total': pagination.total,
        'page': pagination.page,
        'pages': pagination.pages,
        'per_page': per_page,
    })


@documents_bp.route('/<int:doc_id>', methods=['GET'])
@jwt_required()
def get_document(doc_id):
    """Get document metadata."""
    doc = VehicleDocument.query.filter_by(id=doc_id, is_active=True).first_or_404()
    if not can_access_vehicle(get_current_user(), doc.vehicle):
        return jsonify({'error': 'Access denied'}), 403
    return jsonify(doc.to_dict())


@documents_bp.route('/<int:doc_id>/download', methods=['GET'])
@jwt_required()
def download_document(doc_id):
    """Download/view the document file."""
    doc = VehicleDocument.query.filter_by(id=doc_id, is_active=True).first_or_404()
    if not can_access_vehicle(get_current_user(), doc.vehicle):
        return jsonify({'error': 'Access denied'}), 403
    if doc.file_data is not None:
        return send_file(
            BytesIO(doc.file_data),
            mimetype=doc.mime_type or 'application/octet-stream',
            download_name=doc.original_filename,
            as_attachment=False,
        )

    upload_folder = current_app.config.get('UPLOAD_FOLDER', 'uploads')
    file_path = os.path.join(upload_folder, doc.storage_key)
    if not os.path.exists(file_path):
        return jsonify({'error': 'The document file is unavailable.'}), 404

    return send_from_directory(
        upload_folder,
        doc.storage_key,
        download_name=doc.original_filename,
        as_attachment=False
    )


@documents_bp.route('', methods=['POST'])
@jwt_required()
@require_roles('ADMIN', 'FLEET_MANAGER', 'SERVICE_MANAGER', 'VEHICLE_OWNER')
def upload_document():
    """Upload a new vehicle document."""
    if 'file' not in request.files:
        return jsonify({'error': 'No file part in request'}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400

    if not allowed_file(file.filename):
        return jsonify({'error': 'File format not allowed'}), 400

    vehicle_id = request.form.get('vehicle_id', type=int)
    document_type = request.form.get('document_type')
    document_number = (request.form.get('document_number') or '').strip()
    issuing_authority = request.form.get('issuing_authority')
    expiry_date_str = request.form.get('expiry_date')
    notes = request.form.get('notes')

    if not vehicle_id or not document_type or not document_number:
        return jsonify({'error': 'vehicle_id, document_type, and document_number are required'}), 400
    if len(document_number) > 100:
        return jsonify({'error': 'document_number must be 100 characters or fewer'}), 400

    vehicle = Vehicle.query.get_or_404(vehicle_id)
    if not can_access_vehicle(get_current_user(), vehicle):
        return jsonify({'error': 'Access denied'}), 403

    orig_name = secure_filename(file.filename)
    ext = orig_name.rsplit('.', 1)[-1].lower() if '.' in orig_name else ''
    storage_key = f"{uuid.uuid4().hex}.{ext}"
    file_data = file.read()
    if not file_data:
        return jsonify({'error': 'The selected document is empty.'}), 400
    file_size = len(file_data)

    expiry_date = None
    if expiry_date_str:
        try:
            expiry_date = datetime.strptime(expiry_date_str, '%Y-%m-%d').date()
        except ValueError:
            pass

    user_id = get_jwt_identity()

    doc = VehicleDocument(
        vehicle_id=vehicle_id,
        uploaded_by=user_id,
        document_type=document_type,
        original_filename=orig_name,
        storage_key=storage_key,
        file_data=file_data,
        mime_type=file.content_type,
        file_size=file_size,
        expiry_date=expiry_date,
        document_number=document_number,
        issuing_authority=issuing_authority,
        notes=notes,
        is_active=True,
    )
    db.session.add(doc)
    db.session.commit()
    log_action('UPLOAD_DOCUMENT', 'VehicleDocument', doc.id, f"Uploaded document {orig_name} for vehicle {vehicle_id}")
    return jsonify(doc.to_dict()), 201


@documents_bp.route('/<int:doc_id>', methods=['DELETE'])
@jwt_required()
@require_roles('ADMIN', 'FLEET_MANAGER', 'SERVICE_MANAGER', 'VEHICLE_OWNER')
def delete_document(doc_id):
    """Soft delete a document."""
    doc = VehicleDocument.query.filter_by(id=doc_id, is_active=True).first_or_404()
    if not can_access_vehicle(get_current_user(), doc.vehicle):
        return jsonify({'error': 'Access denied'}), 403
    doc.is_active = False
    db.session.commit()
    log_action('DELETE_DOCUMENT', 'VehicleDocument', doc.id, f"Deleted document {doc.original_filename}")
    return jsonify({'message': 'Document deleted successfully'})
