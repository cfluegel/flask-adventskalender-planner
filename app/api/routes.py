from . import api_bp
from flask import jsonify

@api_bp.route('/status')
def status():
    return jsonify({'status': 'ok'})
