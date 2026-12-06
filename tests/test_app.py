"""Run with: python -m pytest  (requires the full requirements.txt)."""
import pytest
from app import create_app
from models import db


@pytest.fixture()
def client(tmp_path):
    app = create_app({"TESTING": True, "WTF_CSRF_ENABLED": False,
                      "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path/'t.db'}", "SECRET_KEY": "test"})
    with app.app_context():
        db.create_all()
    return app.test_client()


def reg(c, email="a@tup.edu.ph", pw="Passw0rdX", confirm=None):
    return c.post("/register", data={"email": email, "password": pw, "confirm": confirm or pw}, follow_redirects=True)


def login(c, email="a@tup.edu.ph", pw="Passw0rdX"):
    return c.post("/login", data={"email": email, "password": pw}, follow_redirects=True)


def test_protected_pages_require_login(client):
    for url in ["/dashboard", "/dataset", "/api/summary", "/outputs/static/fig1_timeseries.png",
                "/outputs/animations/anim1_cumulative_reveal.html", "/outputs/tables/cleaned_data.csv"]:
        r = client.get(url)
        assert r.status_code == 302 and "/login" in r.headers["Location"], url
    assert client.post("/run-analysis").status_code == 302


def test_register_validation_and_duplicate(client):
    assert b"Passwords must match" in reg(client, confirm="Different1").data
    assert b"letter and one number" in reg(client, pw="onlyletters").data
    assert b"Registration successful" in reg(client).data
    assert b"already registered" in reg(client).data


def test_login_logout_flow(client):
    reg(client)
    assert b"Invalid email or password" in login(client, pw="WrongPass1").data
    r = login(client)
    assert b"Research dashboard" in r.data
    assert client.get("/dashboard").status_code == 200
    r = client.post("/logout", follow_redirects=True)
    assert b"signed out" in r.data.lower()
    assert client.get("/dashboard").status_code == 302


def test_output_whitelist_and_logout_is_post_only(client):
    reg(client)
    login(client)
    assert client.get("/outputs/static/../../app.py").status_code == 404
    assert client.get("/outputs/tables/secret.txt").status_code == 404
    assert client.get("/logout").status_code == 405


def test_csrf_enforced():
    app = create_app({"TESTING": True, "SECRET_KEY": "k", "SQLALCHEMY_DATABASE_URI": "sqlite://"})
    r = app.test_client().post("/login", data={"email": "a@b.co", "password": "x"})
    assert r.status_code == 302  # CSRF error handled with a readable redirect, no exception page