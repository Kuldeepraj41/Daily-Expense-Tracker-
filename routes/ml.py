from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from services.ml_service import MLService

ml_bp = Blueprint('ml', __name__)


@ml_bp.route('/suggest-category', methods=['POST'])
@login_required
def suggest_category():
    data = request.get_json()
    if not data or 'description' not in data:
        return jsonify({'error': 'description is required'}), 400
    result = MLService.suggest_category(current_user.id, data['description'])
    return jsonify(result)


@ml_bp.route('/forecast', methods=['GET'])
@login_required
def forecast():
    days = int(request.args.get('days', 30))
    result = MLService.forecast_spending(current_user.id, days)
    return jsonify(result)


@ml_bp.route('/anomalies', methods=['GET'])
@login_required
def anomalies():
    result = MLService.detect_anomalies(current_user.id)
    return jsonify(result)


@ml_bp.route('/burn-rate', methods=['GET'])
@login_required
def burn_rate():
    result = MLService.budget_burn_rate(current_user.id)
    return jsonify(result)


@ml_bp.route('/insights', methods=['GET'])
@login_required
def insights():
    result = MLService.generate_insights(current_user.id)
    return jsonify(result)
