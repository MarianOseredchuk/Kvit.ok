import os
import datetime
from flask import Blueprint, request, jsonify, current_app, abort
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from app.extensions import db
from app.models import insert_with_id, to_id, to_text
from app.utils import allowed_file

events_bp = Blueprint('events', __name__)

@events_bp.route('/api/events')
def get_events():
    events = db.events.find().sort('_id', 1)
    result = []
    for event in events:
        result.append({
            'id': event['_id'],
            'title': event.get('title'),
            'date': event.get('date'),
            'time': event.get('time'),
            'location': event.get('location'),
            'type': event.get('type'),
            'price': event.get('price'),
            'remaining_seats': event.get('remaining_seats'),
            'description': event.get('description'),
            'image_url': event.get('image_url')
        })
    return jsonify(result)

@events_bp.route('/api/create_event', methods=['POST'])
@login_required
def create_event():
    if current_user.role not in ['organizer', 'admin']:
        return jsonify({'success': False, 'message': 'Доступ заборонено!'}), 403

    data = request.form
    files = request.files.getlist('images')
    saved_filenames = []
    
    for file in files:
        if file and allowed_file(file.filename, current_app.config['ALLOWED_EXTENSIONS']):
            filename = secure_filename(file.filename)
            timestamp = datetime.datetime.now().strftime("%Y%m%d%H%M%S")
            unique_filename = f"{timestamp}_{filename}"
            
            file.save(os.path.join(current_app.config['UPLOAD_FOLDER'], unique_filename))
            saved_filenames.append(unique_filename)
            
    image_string = ",".join(saved_filenames)

    try:
        title = to_text(data.get('title'))
        if title is None:
            return jsonify({'success': False, 'message': 'Вкажіть назву!'})
        insert_with_id(db.events, {
            'title': title,
            'date': to_text(data.get('date')),
            'time': to_text(data.get('time')),
            'location': to_text(data.get('location')),
            'type': to_text(data.get('type')),
            'price': int(data.get('price', 0)),
            'description': data.get('description', ''),
            'image_url': image_string,
            'total_seats': int(data.get('total_seats', 0)),
            'remaining_seats': int(data.get('remaining_seats', 0))
        })
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

@events_bp.route('/api/book_ticket', methods=['POST'])
@login_required
def book_ticket():
    data = request.get_json()
    event_id = to_id(data.get('event_id'))
    
    event = db.events.find_one({'_id': event_id})
    if not event:
        return jsonify({'success': False, 'message': 'Подію не знайдено'})
        
    if event_id in current_user.booked_events:
        return jsonify({'success': False, 'message': 'Ви вже зареєстровані!'})
        
    if event['remaining_seats'] <= 0:
        return jsonify({'success': False, 'message': 'Місця закінчились.'})

    try:
        # Умови у фільтрах не дають двом запитам забрати одне місце
        added = db.users.update_one(
            {'_id': current_user.id, 'booked_events': {'$ne': event_id}},
            {'$push': {'booked_events': event_id}})
        if not added.modified_count:
            return jsonify({'success': False, 'message': 'Ви вже зареєстровані!'})
        taken = db.events.update_one(
            {'_id': event_id, 'remaining_seats': {'$gt': 0}},
            {'$inc': {'remaining_seats': -1}})
        if not taken.modified_count:
            db.users.update_one({'_id': current_user.id}, {'$pull': {'booked_events': event_id}})
            return jsonify({'success': False, 'message': 'Місця закінчились.'})
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

@events_bp.route('/api/cancel_ticket', methods=['POST'])
@login_required
def cancel_ticket():
    data = request.get_json()
    event_id = to_id(data.get('event_id'))
    
    event = db.events.find_one({'_id': event_id})
    if not event:
        return jsonify({'success': False, 'message': 'Подію не знайдено'})
        
    if event_id not in current_user.booked_events:
        return jsonify({'success': False, 'message': 'Ви не зареєстровані на цю подію!'})

    try:
        removed = db.users.update_one(
            {'_id': current_user.id, 'booked_events': event_id},
            {'$pull': {'booked_events': event_id}})
        if removed.modified_count:
            db.events.update_one({'_id': event_id}, {'$inc': {'remaining_seats': 1}})
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

@events_bp.route('/api/my_events')
@login_required
def get_my_events():
    events = db.events.find({'_id': {'$in': current_user.booked_events}}).sort('_id', 1)
    result = []
    for event in events:
        result.append({
            'id': event['_id'],
            'title': event.get('title'),
            'date': event.get('date'),
            'time': event.get('time'),
            'location': event.get('location'),
            'type': event.get('type'),
            'price': event.get('price'),
            'description': event.get('description'),
            'image_url': event.get('image_url')
        })
    return jsonify(result)

@events_bp.route('/api/event/<int:event_id>')
def get_single_event(event_id):
    event = db.events.find_one({'_id': to_id(event_id)})
    if not event:
        abort(404)
    return jsonify({
        'id': event['_id'],
        'title': event.get('title'),
        'date': event.get('date'),
        'time': event.get('time'),
        'location': event.get('location'),
        'price': event.get('price'),
        'total_seats': event.get('total_seats'),
        'description': event.get('description'),
        'image_url': event.get('image_url')
    })