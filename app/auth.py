"""Authentication views."""

from urllib.parse import urlparse

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_user, logout_user
from sqlalchemy import func

from .extensions import db
from .forms import SignInForm, SignUpForm
from .models import User

auth = Blueprint("auth", __name__, url_prefix="/auth")


def _safe_next_url(value: str | None) -> str | None:
    if not value:
        return None
    parsed = urlparse(value)
    if parsed.netloc or parsed.scheme:
        return None
    return value if value.startswith("/") else None


@auth.route("/signup", methods=["GET", "POST"])
def signup():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    form = SignUpForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        if db.session.scalar(db.select(User).where(func.lower(User.email) == email)):
            form.email.errors.append("An account with this email already exists.")
        else:
            user = User(email=email)
            user.set_password(form.password.data)
            db.session.add(user)
            db.session.commit()
            flash("Account created. You can now sign in.", "success")
            return redirect(url_for("auth.signin"))
    return render_template("auth/signup.html", form=form, active_page="signup")


@auth.route("/signin", methods=["GET", "POST"])
def signin():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    form = SignInForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        user = db.session.scalar(db.select(User).where(func.lower(User.email) == email))
        if user is None or not user.check_password(form.password.data):
            flash("Email or password is incorrect.", "error")
        else:
            login_user(user)
            return redirect(_safe_next_url(request.args.get("next")) or url_for("main.dashboard"))
    return render_template("auth/signin.html", form=form, active_page="signin")


@auth.post("/logout")
def logout():
    logout_user()
    return redirect(url_for("auth.logout_confirmation"))


@auth.get("/logout-confirmation")
def logout_confirmation():
    return render_template("auth/logout_confirmation.html", active_page="logout")
