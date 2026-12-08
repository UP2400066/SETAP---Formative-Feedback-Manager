from flask import Flask, jsonify

from .config import Config
from .extensions import db, login_manager
from .services.validation import ValidationError


def create_app(config_object=Config):
    app = Flask(__name__)
    app.config.from_object(config_object)

    db.init_app(app)
    login_manager.init_app(app)

    from .routes.api import api_bp
    from .routes.auth import auth_bp

    app.register_blueprint(auth_bp, url_prefix="/api")
    app.register_blueprint(api_bp, url_prefix="/api")

    @app.get("/")
    def index():
        return app.send_static_file("index.html")

    @app.errorhandler(ValidationError)
    def handle_validation(error):
        return jsonify(error=str(error)), 400

    @app.errorhandler(403)
    def handle_forbidden(_error):
        return jsonify(error="forbidden"), 403

    @app.errorhandler(404)
    def handle_not_found(_error):
        return jsonify(error="not found"), 404

    with app.app_context():
        db.create_all()

    return app
