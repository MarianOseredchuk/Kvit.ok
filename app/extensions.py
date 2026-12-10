from flask_login import LoginManager
from pymongo import MongoClient


class Mongo:
    """Підключення до MongoDB. Колекції: users, events."""

    def init_app(self, app):
        client = MongoClient(app.config['MONGO_URI'], serverSelectionTimeoutMS=5000)
        database = client[app.config['MONGO_DB']]
        self.users = database['users']
        self.events = database['events']


db = Mongo()
login_manager = LoginManager()
login_manager.login_view = 'auth.login_page' # Вказуємо blueprint.view
