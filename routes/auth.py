from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify, current_app
from flask_login import login_user, logout_user, login_required, current_user
from database.db import db
from database.models import User
from authlib.integrations.flask_client import OAuth
import os

auth_bp = Blueprint('auth', __name__)
oauth = OAuth()

# Initialize Google OAuth helper
def init_oauth(app):
    oauth.init_app(app)
    oauth.register(
        name='google',
        client_id=app.config.get('GOOGLE_CLIENT_ID'),
        client_secret=app.config.get('GOOGLE_CLIENT_SECRET'),
        server_metadata_url='https://accounts.google.com/.well-known/openid-configuration',
        client_kwargs={
            'scope': 'openid email profile'
        }
    )

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        data = request.get_json() if request.is_json else request.form
        email = data.get('email')
        password = data.get('password')
        remember = True if data.get('remember') else False

        user = User.query.filter_by(email=email).first()

        if not user or not user.check_password(password):
            if request.is_json:
                return jsonify({'error': 'Invalid email or password'}), 401
            flash('Invalid email or password', 'error')
            return redirect(url_for('auth.login'))

        login_user(user, remember=remember)
        if request.is_json:
            return jsonify({'message': 'Logged in successfully', 'redirect': url_for('index')})
        return redirect(url_for('index'))

    return render_template('login.html')

@auth_bp.route('/signup', methods=['GET', 'POST'])
def signup():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        data = request.get_json() if request.is_json else request.form
        email = data.get('email')
        password = data.get('password')
        full_name = data.get('full_name')

        if User.query.filter_by(email=email).first():
            if request.is_json:
                return jsonify({'error': 'Email address already exists'}), 400
            flash('Email address already exists', 'error')
            return redirect(url_for('auth.signup'))

        new_user = User(email=email, full_name=full_name)
        new_user.set_password(password)

        db.session.add(new_user)
        db.session.commit()

        login_user(new_user)
        if request.is_json:
            return jsonify({'message': 'Account created successfully', 'redirect': url_for('index')})
        return redirect(url_for('index'))

    return render_template('signup.html')

@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('auth.login'))

# ── Google OAuth Routes ──────────────────────────

@auth_bp.route('/login/google')
def google_login():
    redirect_uri = url_for('auth.google_authorize', _external=True)
    return oauth.google.authorize_redirect(redirect_uri)

@auth_bp.route('/login/google/authorize')
def google_authorize():
    try:
        token = oauth.google.authorize_access_token()
        user_info = token.get('userinfo')
    except Exception as e:
        flash(f'Google authentication failed: {str(e)}', 'error')
        return redirect(url_for('auth.login'))
    
    if not user_info:
        flash('Failed to fetch user info from Google.', 'error')
        return redirect(url_for('auth.login'))

    user = User.query.filter_by(email=user_info['email']).first()

    if not user:
        # Create new user if not exists
        user = User(
            email=user_info['email'],
            full_name=user_info.get('name'),
            google_id=user_info.get('sub'),
            profile_pic=user_info.get('picture')
        )
        db.session.add(user)
        db.session.commit()
    else:
        # Update existing user info if matched by email
        if not user.google_id:
            user.google_id = user_info.get('sub')
        if not user.profile_pic:
            user.profile_pic = user_info.get('picture')
        db.session.commit()

    login_user(user)
    return redirect(url_for('index'))

@auth_bp.route('/api/me')
@login_required
def get_me():
    return jsonify(current_user.to_dict())
