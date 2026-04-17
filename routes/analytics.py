from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from services.analytics_service import AnalyticsService

analytics_bp = Blueprint('analytics', __name__)


@analytics_bp.route('/summary', methods=['GET'])
@login_required
def summary():
    return jsonify(AnalyticsService.get_summary(current_user.id))


@analytics_bp.route('/by-category', methods=['GET'])
@login_required
def by_category():
    return jsonify(AnalyticsService.by_category(current_user.id))


@analytics_bp.route('/by-date', methods=['GET'])
@login_required
def by_date():
    period = request.args.get('period', 'daily')
    days = int(request.args.get('days', 30))
    return jsonify(AnalyticsService.by_date(current_user.id, period, days))


@analytics_bp.route('/monthly', methods=['GET'])
@login_required
def monthly():
    return jsonify(AnalyticsService.monthly_breakdown(current_user.id))


@analytics_bp.route('/budget-vs-actual', methods=['GET'])
@login_required
def budget_vs_actual():
    return jsonify(AnalyticsService.budget_vs_actual(current_user.id))


@analytics_bp.route('/recent', methods=['GET'])
@login_required
def recent():
    limit = int(request.args.get('limit', 10))
    return jsonify(AnalyticsService.recent_expenses(current_user.id, limit))
