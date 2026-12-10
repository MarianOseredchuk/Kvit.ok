"""Одноразове перенесення даних з instance/kvitok.db (SQLite) у MongoDB."""
import os
import sqlite3
import sys

from app import create_app
from app.extensions import db

SOURCE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'instance', 'kvitok.db')


def migrate():
    if db.users.count_documents({}) or db.events.count_documents({}):
        sys.exit('У MongoDB вже є дані, нічого не змінено.')

    connection = sqlite3.connect(SOURCE)
    connection.row_factory = sqlite3.Row

    events = []
    for row in connection.execute('SELECT * FROM event ORDER BY id'):
        document = dict(row)
        document['_id'] = document.pop('id')
        events.append(document)

    users = []
    for row in connection.execute('SELECT * FROM user ORDER BY id'):
        document = dict(row)
        document['_id'] = document.pop('id')
        bookings = connection.execute(
            'SELECT event_id FROM bookings WHERE user_id = ? ORDER BY event_id', (document['_id'],))
        document['booked_events'] = [booking['event_id'] for booking in bookings]
        users.append(document)

    connection.close()
    if events:
        db.events.insert_many(events)
    if users:
        db.users.insert_many(users)
    print(f'Перенесено: користувачів {len(users)}, подій {len(events)}.')


if __name__ == '__main__':
    create_app()
    migrate()
