from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from services.expense_service import ExpenseService
from database.db import seed_sample_expenses, db
import io
import pandas as pd
from datetime import date

expenses_bp = Blueprint('expenses', __name__)


@expenses_bp.route('/', methods=['GET'])
@login_required
def list_expenses():
    category = request.args.get('category')
    subcategory = request.args.get('subcategory')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    search = request.args.get('search')
    sort_by = request.args.get('sort_by', 'date')
    order = request.args.get('order', 'desc')
    return jsonify(ExpenseService.get_all(current_user.id, category, subcategory, start_date, end_date, search, sort_by, order))


@expenses_bp.route('/<int:expense_id>', methods=['GET'])
@login_required
def get_expense(expense_id):
    return jsonify(ExpenseService.get_by_id(current_user.id, expense_id))


@expenses_bp.route('/', methods=['POST'])
@login_required
def create_expense():
    data = request.get_json()
    if not data or not all(k in data for k in ('amount', 'description', 'category', 'date')):
        return jsonify({'error': 'Missing required fields: amount, description, category, date'}), 400
    return jsonify(ExpenseService.create(current_user.id, data)), 201


@expenses_bp.route('/<int:expense_id>', methods=['PUT'])
@login_required
def update_expense(expense_id):
    data = request.get_json()
    return jsonify(ExpenseService.update(current_user.id, expense_id, data))


@expenses_bp.route('/<int:expense_id>', methods=['DELETE'])
@login_required
def delete_expense(expense_id):
    return jsonify(ExpenseService.delete(current_user.id, expense_id))


@expenses_bp.route('/categories', methods=['GET'])
@login_required
def list_categories():
    return jsonify(ExpenseService.get_categories())


@expenses_bp.route('/categories', methods=['POST'])
@login_required
def create_category():
    data = request.get_json()
    if not data or 'name' not in data:
        return jsonify({'error': 'Category name is required'}), 400
    return jsonify(ExpenseService.create_category(data)), 201


@expenses_bp.route('/budgets', methods=['GET'])
@login_required
def list_budgets():
    return jsonify(ExpenseService.get_budgets(current_user.id))


@expenses_bp.route('/budgets', methods=['POST'])
@login_required
def set_budget():
    data = request.get_json()
    if not data or not all(k in data for k in ('category', 'limit_amount')):
        return jsonify({'error': 'category and limit_amount are required'}), 400
    return jsonify(ExpenseService.set_budget(current_user.id, data)), 201


@expenses_bp.route('/budgets/<int:budget_id>', methods=['DELETE'])
@login_required
def delete_budget(budget_id):
    return jsonify(ExpenseService.delete_budget(current_user.id, budget_id))


@expenses_bp.route('/seed', methods=['POST'])
@login_required
def seed_data():
    from database.models import Expense
    from datetime import timedelta
    
    if Expense.query.filter_by(user_id=current_user.id).count() > 0:
        return jsonify({'message': 'Sample data already exists', 'count': 0}), 201

    sample_data = [
        ('Food & Dining',    'Starbucks coffee',         4.50,  -1),
        ('Food & Dining',    'Lunch at Subway',          9.75,  -2),
        ('Food & Dining',    'Grocery shopping',         62.30, -3),
        ('Transportation',  'Uber ride to office',       12.50, -1),
        ('Shopping',        'Amazon order - headphones', 89.99, -2),
        ('Entertainment',   'Netflix subscription',      15.99, -1),
        ('Utilities',       'Electricity bill',          95.40, -3),
        ('Housing',         'Rent payment',              1200.00,-1),
    ]

    today = date.today()
    expenses = []
    for category, description, amount, day_offset in sample_data:
        expense_date = today + timedelta(days=day_offset)
        expenses.append(Expense(
            user_id=current_user.id,
            amount=amount,
            description=description,
            category=category,
            date=expense_date,
            notes='',
            is_recurring=False,
            currency='USD'
        ))

    db.session.add_all(expenses)
    db.session.commit()
    return jsonify({'message': 'Sample data seeded successfully', 'count': len(expenses)}), 201


@expenses_bp.route('/clear/preview', methods=['POST'])
@login_required
def preview_clear():
    from database.models import Expense
    data = request.get_json() or {}
    mode = data.get('mode', 'all')
    try:
        query = Expense.query.filter_by(user_id=current_user.id)
        if mode == 'date_range':
            date_from = data.get('date_from')
            date_to   = data.get('date_to')
            if date_from:
                query = query.filter(Expense.date >= date.fromisoformat(date_from))
            if date_to:
                query = query.filter(Expense.date <= date.fromisoformat(date_to))
        elif mode == 'category':
            cats = data.get('categories', [])
            if cats:
                query = query.filter(Expense.category.in_(cats))
            else:
                return jsonify({'count': 0, 'note': 'No categories selected'})
        elif mode == 'single_date':
            single = data.get('single_date')
            if single:
                query = query.filter(Expense.date == date.fromisoformat(single))
        return jsonify({'count': query.count()})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@expenses_bp.route('/clear', methods=['DELETE'])
@login_required
def clear_all_data():
    from database.models import Expense, Budget
    data = request.get_json() or {}
    mode = data.get('mode', 'all')

    try:
        if mode == 'all':
            expenses = Expense.query.filter_by(user_id=current_user.id).all()
            expense_count = len(expenses)
            for e in expenses:
                db.session.delete(e)
            
            budgets_deleted = 0
            if data.get('clear_budgets', True):
                budgets = Budget.query.filter_by(user_id=current_user.id).all()
                budgets_deleted = len(budgets)
                for b in budgets:
                    db.session.delete(b)
            
            db.session.commit()
            return jsonify({
                'message': 'All data cleared successfully',
                'expenses_deleted': expense_count,
                'budgets_deleted':  budgets_deleted,
            })

        elif mode == 'date_range':
            date_from = data.get('date_from')
            date_to   = data.get('date_to')
            query = Expense.query.filter_by(user_id=current_user.id)
            if date_from:
                query = query.filter(Expense.date >= date.fromisoformat(date_from))
            if date_to:
                query = query.filter(Expense.date <= date.fromisoformat(date_to))
            expenses = query.all()
            count = len(expenses)
            for e in expenses:
                db.session.delete(e)
            db.session.commit()
            return jsonify({
                'message': f'Deleted {count} expense(s) in the selected date range',
                'expenses_deleted': count,
                'budgets_deleted': 0,
            })

        elif mode == 'single_date':
            single = data.get('single_date')
            if not single:
                return jsonify({'error': 'single_date is required'}), 400
            expenses = Expense.query.filter_by(user_id=current_user.id).filter(Expense.date == date.fromisoformat(single)).all()
            count = len(expenses)
            for e in expenses:
                db.session.delete(e)
            db.session.commit()
            return jsonify({
                'message': f'Deleted {count} expense(s) on {single}',
                'expenses_deleted': count,
                'budgets_deleted': 0,
            })

        elif mode == 'category':
            cats = data.get('categories', [])
            if not cats:
                return jsonify({'error': 'No categories specified'}), 400
            expenses = Expense.query.filter_by(user_id=current_user.id).filter(Expense.category.in_(cats)).all()
            count = len(expenses)
            for e in expenses:
                db.session.delete(e)
            db.session.commit()
            return jsonify({
                'message': f'Deleted {count} expense(s) from {len(cats)} categor{"y" if len(cats)==1 else "ies"}',
                'expenses_deleted': count,
                'budgets_deleted': 0,
            })

        return jsonify({'error': f'Unknown mode: {mode}'}), 400

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@expenses_bp.route('/upload', methods=['POST'])
@login_required
def upload_csv():
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400

    file = request.files['file']
    if not file.filename or not file.filename.lower().endswith('.csv'):
        return jsonify({'error': 'Only CSV files are accepted'}), 400

    REQUIRED_COLS = {'date', 'description', 'amount', 'category'}

    try:
        stream  = io.StringIO(file.stream.read().decode('utf-8-sig'))
        df      = pd.read_csv(stream)
        df.columns = [c.strip().lower() for c in df.columns]

        missing = REQUIRED_COLS - set(df.columns)
        if missing:
            return jsonify({'error': f'Missing columns: {", ".join(missing)}'}), 422

        imported = 0
        skipped  = 0
        errors   = []

        for idx, row in df.iterrows():
            try:
                expense_data = {
                    'amount':       float(str(row['amount']).replace(',', '')),
                    'description':  str(row['description']).strip(),
                    'category':     str(row['category']).strip(),
                    'date':         pd.to_datetime(str(row['date']).strip()).date().isoformat(),
                    'notes':        str(row.get('notes', '') or '').strip(),
                    'is_recurring': str(row.get('is_recurring', 'false')).lower() in ('true', '1', 'yes'),
                    'currency':     str(row.get('currency', 'USD')).strip().upper() or 'USD',
                }
                ExpenseService.create(current_user.id, expense_data)
                imported += 1
            except Exception as row_err:
                skipped += 1
                errors.append(f'Row {idx + 2}: {str(row_err)}')

        return jsonify({'message': f'Import complete: {imported} imported, {skipped} skipped.', 'imported': imported, 'skipped': skipped}), 201
    except Exception as e:
        return jsonify({'error': f'Failed to parse CSV: {str(e)}'}), 500
