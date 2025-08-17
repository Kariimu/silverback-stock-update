import os
import uuid
from flask import Blueprint, request, jsonify, send_file
from werkzeug.utils import secure_filename
from src.stock_processor import process_excel_report

stock_bp = Blueprint('stock', __name__)

# Configuration
UPLOAD_FOLDER = '/tmp/stock_uploads'
ALLOWED_EXTENSIONS = {'xlsx'}

# Ensure upload directory exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


def allowed_file(filename):
    """Check if file has allowed extension"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@stock_bp.route('/upload', methods=['POST'])
def upload_stock_report():
    """Handle stock report file upload and processing"""
    try:
        # Check if file is present in request
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400

        file = request.files['file']

        # Check if file is selected
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400

        # Validate file type
        if not allowed_file(file.filename):
            return jsonify({'error': 'Invalid file type. Only .xlsx files are allowed'}), 400

        # Validate filename (should be 'Stock Report.xlsx')
        if file.filename != 'Stock Report.xlsx':
            return jsonify({'error': 'File must be named "Stock Report.xlsx"'}), 400

        # Generate unique session ID for this processing
        session_id = str(uuid.uuid4())
        session_dir = os.path.join(UPLOAD_FOLDER, session_id)
        os.makedirs(session_dir, exist_ok=True)

        # Save uploaded file
        filename = secure_filename(file.filename)
        file_path = os.path.join(session_dir, filename)
        file.save(file_path)

        # Process the file
        cleaned_path, zid_path = process_excel_report(file_path, session_dir)

        return jsonify({
            'success': True,
            'message': 'File processed successfully',
            'session_id': session_id,
            'files': {
                'cleaned_stock_report': 'cleaned_stock_report.xlsx',
                'zid_products_update': 'Zid-Products-update.xlsx'
            }
        }), 200

    except Exception as e:
        return jsonify({'error': f'Processing failed: {str(e)}'}), 500


@stock_bp.route('/download/<session_id>/<filename>')
def download_file(session_id, filename):
    """Download processed files"""
    try:
        # Validate session ID format
        uuid.UUID(session_id)

        # Validate filename
        allowed_files = ['cleaned_stock_report.xlsx', 'Zid-Products-update.xlsx']
        if filename not in allowed_files:
            return jsonify({'error': 'Invalid filename'}), 400

        session_dir = os.path.join(UPLOAD_FOLDER, session_id)
        file_path = os.path.join(session_dir, filename)

        if not os.path.exists(file_path):
            return jsonify({'error': 'File not found'}), 404

        return send_file(file_path, as_attachment=True, download_name=filename)

    except ValueError:
        return jsonify({'error': 'Invalid session ID'}), 400
    except Exception as e:
        return jsonify({'error': f'Download failed: {str(e)}'}), 500


@stock_bp.route('/status/<session_id>')
def get_status(session_id):
    """Get processing status for a session"""
    try:
        # Validate session ID format
        uuid.UUID(session_id)

        session_dir = os.path.join(UPLOAD_FOLDER, session_id)

        if not os.path.exists(session_dir):
            return jsonify({'error': 'Session not found'}), 404

        # Check if output files exist
        cleaned_path = os.path.join(session_dir, 'cleaned_stock_report.xlsx')
        zid_path = os.path.join(session_dir, 'Zid-Products-update.xlsx')

        files_ready = {
            'cleaned_stock_report': os.path.exists(cleaned_path),
            'zid_products_update': os.path.exists(zid_path)
        }

        return jsonify({
            'session_id': session_id,
            'status': 'completed' if all(files_ready.values()) else 'processing',
            'files_ready': files_ready
        }), 200

    except ValueError:
        return jsonify({'error': 'Invalid session ID'}), 400
    except Exception as e:
        return jsonify({'error': f'Status check failed: {str(e)}'}), 500