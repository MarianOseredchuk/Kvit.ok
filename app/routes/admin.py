from flask import Blueprint, render_template, request, jsonify, redirect, url_for
from flask_login import login_required, current_user
from werkzeug.security import generate_password_hash
from app.extensions import db
from app.models import to_id, to_text

admin_bp = Blueprint('admin', __name__)

@admin_bp.route('/admin')
@login_required
def admin_panel():
    if current_user.role != 'admin':
        return redirect(url_for('main.dashboard_page'))
    return render_template('admin.html')

@admin_bp.route('/api/admin/users')
@login_required
def get_all_users():
    if current_user.role != 'admin': return jsonify([]), 403
    users = db.users.find().sort('_id', 1)
    result = []
    for u in users:
        result.append({'id': u['_id'], 'name': u['name'], 'email': u.get('email'), 'role': u.get('role')})
    return jsonify(result)

@admin_bp.route('/api/admin/update_event/<int:event_id>', methods=['PUT'])
@login_required
def update_event(event_id):
    if current_user.role != 'admin': return jsonify({'success': False, 'message': 'Доступ заборонено'}), 403
    event = db.events.find_one({'_id': event_id})
    if not event: return jsonify({'success': False, 'message': 'Подію не знайдено'})
    data = request.get_json()
    try:
        title = to_text(data.get('title'))
        if title is None:
            return jsonify({'success': False, 'message': 'Вкажіть назву!'})
        db.events.update_one({'_id': event_id}, {'$set': {
            'title': title,
            'date': to_text(data.get('date')),
            'time': to_text(data.get('time')),
            'location': to_text(data.get('location')),
            'price': int(data.get('price')),
            'total_seats': int(data.get('total_seats'))
        }})
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

@admin_bp.route('/api/admin/delete_event/<int:event_id>', methods=['DELETE'])
@login_required
def delete_event(event_id):
    if current_user.role != 'admin': return jsonify({'success': False, 'message': 'Доступ заборонено'}), 403
    event = db.events.find_one({'_id': event_id})
    if not event: return jsonify({'success': False, 'message': 'Не знайдено'})
    try:
        db.users.update_many({}, {'$pull': {'booked_events': event_id}})
        db.events.delete_one({'_id': event_id})
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

@admin_bp.route('/api/admin/delete_user/<int:user_id>', methods=['DELETE'])
@login_required
def delete_user(user_id):
    if current_user.role != 'admin': return jsonify({'success': False, 'message': 'Доступ заборонено'}), 403
    user = db.users.find_one({'_id': to_id(user_id)})
    if not user: return jsonify({'success': False, 'message': 'Не знайдено'})
    if user['_id'] == current_user.id:
        return jsonify({'success': False, 'message': 'Не можна видалити самого себе!'})
    try:
        db.users.delete_one({'_id': user_id})
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})