import os

from flask import Flask
from .extensions import db, migrate, login_manager, mail
from .initial_data import ensure_initial_data
from .main import main_bp
# from .api import api_bp

def create_app(config_object: str | None = None):
    config_name = config_object or os.environ.get("FLASK_APP_CONFIG", "config.Config")
    app = Flask(__name__)
    app.config.from_object(config_name)

    # Extensions initialisieren
    db.init_app(app)
    migrate.init_app(app, db)
    mail.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'main.login'
    login_manager.login_message_category = 'info'

    # Blueprints registrieren
    app.register_blueprint(main_bp)
    # app.register_blueprint(api_bp, url_prefix='/api')

    with app.app_context():
        if not os.environ.get("FLASK_SKIP_INITIAL_DATA"):
            ensure_initial_data()

    return app
