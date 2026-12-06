"""WINDMETRICS Flask application factory."""

import os
import secrets
from pathlib import Path

from flask import Flask
from flask_login import current_user

from .services.database import init_db
from .extensions import csrf, db, login_manager


BASE_DIR = Path(__file__).resolve().parents[1]


def create_app(test_config: dict | None = None) -> Flask:
    # Load environment configuration before creating the Flask config.
    try:
        from dotenv import load_dotenv

        load_dotenv(BASE_DIR / ".env")
    except ImportError:
        pass

    app = Flask(__name__)
    app.config.from_mapping(
        # A missing development key is generated per process; deployments must
        # provide SECRET_KEY through .env or the process environment.
        SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
        SQLALCHEMY_DATABASE_URI=os.environ.get(
            "DATABASE_URL", f"sqlite:///{(BASE_DIR / 'data' / 'accounts.sqlite3').as_posix()}"
        ),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        JSON_SORT_KEYS=False,
    )

    if test_config:
        app.config.update(test_config)

    init_db()
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    login_manager.login_view = "auth.signin"
    login_manager.login_message = "Please sign in to access the WINDMETRICS analysis."

    from .models import User

    @login_manager.user_loader
    def load_user(user_id: str):
        return db.session.get(User, int(user_id))

    with app.app_context():
        db.create_all()

    from .routes import main
    from .auth import auth

    app.register_blueprint(main)
    app.register_blueprint(auth)

    @app.context_processor
    def inject_project_metadata():
        return {
            "project_name": "WINDMETRICS",
            "student_name": "CYRUS JUSTINE BARRIENTOS",
            "student_id": "TUPM-26-4184",
            "topic_id": "REN-01",
            "is_authenticated": current_user.is_authenticated,
        }

    @app.errorhandler(400)
    def bad_request(error):
        return _error_page("Invalid request", getattr(error, "description", "Please check your filters."), 400)

    @app.errorhandler(404)
    def not_found(error):
        return _error_page("Page not found", "The requested page does not exist.", 404)

    @app.errorhandler(500)
    def server_error(error):
        return _error_page("Something went wrong", "The application could not complete that request.", 500)

    return app


def _error_page(title: str, message: str, status: int):
    from flask import render_template

    return render_template("error.html", title=title, message=message), status
