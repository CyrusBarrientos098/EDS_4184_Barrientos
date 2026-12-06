import csv
import io
import re
import secrets

import pytest

from app import create_app
from app.extensions import db
from app.services.analysis import get_data, get_quality_report
from app.services.pipeline import run_pipeline


@pytest.fixture()
def app():
    application = create_app({
        "TESTING": True,
        "SECRET_KEY": secrets.token_hex(32),
        "WTF_CSRF_ENABLED": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
    })
    with application.app_context():
        db.drop_all()
        db.create_all()
    yield application


@pytest.fixture()
def client(app):
    return app.test_client()


def csrf_token(response):
    match = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', response.get_data(as_text=True))
    assert match, "Expected a Flask-WTF CSRF token in the form."
    return match.group(1)


def sign_up(client, email="student@example.com", password="password123"):
    page = client.get("/auth/signup")
    return client.post(
        "/auth/signup",
        data={"csrf_token": csrf_token(page), "email": email, "password": password, "confirm_password": password},
        follow_redirects=True,
    )


def sign_in(client, email="student@example.com", password="password123"):
    page = client.get("/auth/signin")
    return client.post(
        "/auth/signin",
        data={"csrf_token": csrf_token(page), "email": email, "password": password},
        follow_redirects=False,
    )


def authenticated_client(client):
    sign_up(client)
    assert sign_in(client).status_code == 302
    return client


def test_source_and_pipeline_use_real_dataset():
    frame = get_data()
    quality = get_quality_report(frame)
    report = run_pipeline()
    assert len(frame) == 50530
    assert quality["columns"] == 5
    assert quality["missing_values"] == 0
    assert quality["duplicate_rows"] == 0
    assert report["cleaning"]["final_rows"] == 50530
    assert "variance" in report["statistics"][0]
    assert "skewness" in report["statistics"][0]
    assert report["results"]["deviation_iqr"] > 0
    assert report["results"]["correlation"] > 0.9
    assert len(report["period_comparison"]) == 4


def test_auth_pages_and_protected_routes(client):
    assert client.get("/auth/signup").status_code == 200
    assert b"animated-card" in client.get("/auth/signup").data
    assert client.get("/auth/signin").status_code == 200
    protected_paths = (
        "/", "/methodology", "/results", "/api/analysis", "/export.csv",
        "/downloads/static/deviation_distribution.png",
        "/downloads/animation/power_over_time.html",
    )
    for path in protected_paths:
        response = client.get(path)
        assert response.status_code == 302
        assert response.headers["Location"].startswith("/auth/signin")


def test_csrf_protects_registration_and_logout(client):
    response = client.post("/auth/signup", data={"email": "student@example.com", "password": "password123", "confirm_password": "password123"})
    assert response.status_code == 400
    authenticated_client(client)
    dashboard = client.get("/")
    assert client.post("/auth/logout").status_code == 400
    response = client.post("/auth/logout", data={"csrf_token": csrf_token(dashboard)})
    assert response.status_code == 302
    assert "/auth/logout-confirmation" in response.headers["Location"]


def test_registration_validation_duplicate_and_password_hash(client):
    response = client.get("/auth/signup")
    invalid = client.post("/auth/signup", data={"csrf_token": csrf_token(response), "email": "not-an-email", "password": "password123", "confirm_password": "different"})
    assert invalid.status_code == 200
    assert b"email" in invalid.data.lower()
    assert sign_up(client).status_code == 200
    duplicate = sign_up(client)
    assert duplicate.status_code == 200
    assert b"already exists" in duplicate.data


def test_login_failure_success_and_logout_confirmation(client):
    sign_up(client)
    failed_login = sign_in(client, password="wrong-password")
    assert failed_login.status_code == 200
    assert b"incorrect" in failed_login.data
    assert sign_in(client).status_code == 302
    dashboard = client.get("/")
    response = client.post("/auth/logout", data={"csrf_token": csrf_token(dashboard)}, follow_redirects=True)
    assert response.status_code == 200
    assert b"safely signed out" in response.data
    assert client.get("/").status_code == 302


def test_filters_analysis_api_and_csv_export(client):
    authenticated_client(client)
    response = client.get("/?start_date=2018-01-01&end_date=2018-01-01&min_speed=5&max_speed=6")
    assert response.status_code == 200
    assert b"Run analysis" in response.data
    api = client.get("/api/analysis?start_date=2018-01-01&end_date=2018-01-01")
    assert api.status_code == 200
    assert api.get_json()["observations"] > 0
    export = client.get("/export.csv?start_date=2018-01-01&end_date=2018-01-01")
    assert export.status_code == 200
    rows = list(csv.reader(io.StringIO(export.data.decode("utf-8-sig"))))
    assert rows[0][-2:] == ["power_deviation_kw", "deviation_pct"]
    assert len(rows) > 1


def test_run_analysis_csrf_and_invalid_filters(client):
    authenticated_client(client)
    dashboard = client.get("/")
    response = client.post("/analysis/run", data={"csrf_token": csrf_token(dashboard), "start_date": "2018-01-01", "end_date": "2018-01-02", "min_speed": "5", "max_speed": "6"})
    assert response.status_code == 302
    assert "start_date=2018-01-01" in response.headers["Location"]
    assert client.get("/?start_date=2018-02-01&end_date=2018-01-01").status_code == 400


def test_static_graph_and_animation_downloads(client):
    authenticated_client(client)
    png = client.get("/downloads/static/actual_vs_theoretical.png")
    assert png.status_code == 200
    assert png.mimetype == "image/png"
    pdf = client.get("/downloads/static/deviation_distribution.pdf")
    assert pdf.status_code == 200
    assert pdf.mimetype == "application/pdf"
    animation = client.get("/downloads/animation/speed_power_growth.html")
    assert animation.status_code == 200
    assert animation.mimetype == "text/html"
    assert b"Plotly" in animation.data and b"Play" in animation.data
