from flask import Flask
from .extensions import db, migrate, login_manager
from .initial_data import ensure_initial_data
from .main import main_bp
# from .api import api_bp

def create_app(config_object='config.Config'):
    app = Flask(__name__)
    app.config.from_object(config_object)

    # Extensions initialisieren
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    login_manager.login_view = 'main.login'
    login_manager.login_message_category = 'info'

    # Blueprints registrieren
    app.register_blueprint(main_bp)
    # app.register_blueprint(api_bp, url_prefix='/api')

    with app.app_context():
        ensure_initial_data()

    return app
