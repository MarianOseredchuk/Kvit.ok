from flask_login import UserMixin
from pymongo.errors import DuplicateKeyError
from app.extensions import db


def to_id(value):
    """ID з запиту -> число, або None, якщо це не число."""
    try:
        return int(value)
    except (TypeError, ValueError, OverflowError):
        return None


def to_text(value):
    """Текстові поля зберігаємо лише рядками (захист від об'єктів з JSON у запитах)."""
    return None if value is None else str(value)


def insert_with_id(collection, document):
    """Додає документ із наступним числовим _id і повертає цей _id."""
    while True:
        last = collection.find_one(sort=[('_id', -1)], projection={'_id': 1})
        document['_id'] = last['_id'] + 1 if last else 1
        try:
            collection.insert_one(document)
            return document['_id']
        except DuplicateKeyError as e:
            # Повторюємо, тільки якщо цей _id щойно зайняв паралельний запит
            if '_id' not in (e.details or {}).get('keyPattern', {}):
                raise


def create_indexes():
    db.users.create_index('name', unique=True)
    # email необов'язковий, тому унікальність лише для заповнених
    db.users.create_index('email', unique=True,
                          partialFilterExpression={'email': {'$type': 'string'}})


def new_user(name, email, password, role='client'):
    return {'name': name, 'email': email, 'password': password,
            'role': role, 'booked_events': []}


class User(UserMixin):
    def __init__(self, document):
        self.id = document['_id']
        self.name = document['name']
        self.email = document.get('email')
        self.password = document['password']
        self.role = document.get('role', 'client')
        self.booked_events = document.get('booked_events', [])  # список ID подій

    @classmethod
    def find(cls, query):
        document = db.users.find_one(query, sort=[('_id', 1)])
        return cls(document) if document else None

    @classmethod
    def get(cls, user_id):
        return cls.find({'_id': to_id(user_id)})
