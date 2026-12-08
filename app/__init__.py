from flask import Flask
from app.config import Config
from app.extensions import db
from app.routes import api
from app.frontend import frontend

def create_app():
    app = Flask(__name__)

    app.config.from_object(Config)

    db.init_app(app)

    app.register_blueprint(api)
    app.register_blueprint(frontend)

    return app
