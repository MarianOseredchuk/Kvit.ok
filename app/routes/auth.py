from flask import Blueprint, render_template, request, jsonify, redirect, url_for
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from app.extensions import db
from app.models import User, insert_with_id, new_user, to_text

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login.html')
def login_page():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard_page'))
    return render_template('login.html')

@auth_bp.route('/register.html')
def register_page():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard_page'))
    return render_template('register.html')

@auth_bp.route('/api/register', methods=['POST'])
def api_register():
    data = request.get_json()
    name = to_text(data.get('name'))
    email = to_text(data.get('email'))
    password = data.get('password')
    role = to_text(data.get('role')) 
    if role is None:
        role = 'client'

    if email and User.find({'email': email}):
        return jsonify({'success': False, 'message': 'Email вже зайнятий!'})
    
    if User.find({'name': name}):
        return jsonify({'success': False, 'message': 'Це ім\'я вже зайняте!'})

    hashed_pw = generate_password_hash(password, method='pbkdf2:sha256')
    if name is None:
        return jsonify({'success': False, 'message': 'Вкажіть ім\'я!'})
    
    try:
        document = new_user(name, email, hashed_pw, role)
        insert_with_id(db.users, document)
        login_user(User(document))
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

@auth_bp.route('/api/login', methods=['POST'])
def api_login():
    data = request.get_json()
    login_input = to_text(data.get('email')) 
    password = data.get('password')

    user = User.find({'$or': [{'email': login_input}, {'name': login_input}]})

    if user and check_password_hash(user.password, password):
        login_user(user)
        return jsonify({'success': True})
    
    return jsonify({'success': False, 'message': 'Невірний логін або пароль'})

@auth_bp.route('/api/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('main.index'))