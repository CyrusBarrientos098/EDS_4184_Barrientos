"""Shared Flask extensions, initialized by the application factory."""

from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import CSRFProtect


db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()

login_manager.login_message = "Please sign in to access the WINDMETRICS analysis."
login_manager.login_message_category = "info"
