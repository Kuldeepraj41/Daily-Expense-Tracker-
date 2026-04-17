from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from services.rag_service import RAGService
from services.analytics_service import AnalyticsService
from services.expense_service import ExpenseService

rag_bp = Blueprint('rag', __name__)

_rag = RAGService()


@rag_bp.route('/query', methods=['POST'])
@login_required
def rag_query():
    data = request.get_json()
    if not data or 'query' not in data:
        return jsonify({'error': 'query field is required'}), 400

    user_query = data['query'].strip()
    if not user_query:
        return jsonify({'error': 'Query cannot be empty'}), 400

    currency = data.get('currency', 'USD').strip().upper() or 'USD'

    expenses = ExpenseService.get_all(current_user.id)
    budgets = ExpenseService.get_budgets(current_user.id)

    result = _rag.query(user_query, expenses, budgets, currency=currency)
    return jsonify(result)


@rag_bp.route('/suggestions', methods=['GET'])
@login_required
def suggestions():
    stats = AnalyticsService.get_summary(current_user.id)
    questions = _rag.get_suggested_questions(stats)
    return jsonify({'questions': questions})
