import os
from urllib.parse import parse_qs, urlparse
os.environ.setdefault("JWT_SECRET", "test-secret-with-more-than-thirty-two-characters")
os.environ.setdefault("DATABASE_URL", "sqlite:///./test-import.db")

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.database import Base, get_db, normalize_database_url
from app.main import app, bootstrap_admin
from app.models import User
from app.security import hash_password

engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base.metadata.create_all(bind=engine)

def override_db():
    db = TestingSession()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_db
client = TestClient(app)


def test_normalize_database_url_for_psycopg():
    assert normalize_database_url("postgres://user:pass@host/db") == "postgresql+psycopg://user:pass@host/db"
    assert normalize_database_url("postgresql://user:pass@host/db") == "postgresql+psycopg://user:pass@host/db"
    assert normalize_database_url("sqlite:///./greentrack.db") == "sqlite:///./greentrack.db"


def headers(token):
    return {"Authorization": f"Bearer {token}"}


def setup_function():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def register_user():
    response = client.post("/api/auth/register", json={
        "full_name": "Test Grower", "username": "testgrower", "email": "grower@example.com",
        "phone": "+911234567890", "village": "Greenfield", "district": "Mysuru", "password": "long-secure-password",
    })
    assert response.status_code == 201
    return response.json()


def test_registration_login_and_admin_role_protection():
    data = register_user()
    assert data["user"]["role"] == "user"
    assert "password" not in data["user"] and "password_hash" not in data["user"]
    assert client.get("/api/admin/dashboard", headers=headers(data["access_token"])).status_code == 403
    login = client.post("/api/auth/login", json={"email": "grower@example.com", "password": "long-secure-password"})
    assert login.status_code == 200
    assert client.post("/api/auth/admin-login", json={"email": "grower@example.com", "password": "long-secure-password"}).status_code == 401
    assert client.get("/api/admin/logins", headers=headers(login.json()["access_token"])).status_code == 403


def test_login_accepts_registered_username():
    register_user()
    login = client.post("/api/auth/login", json={
        "identifier": "testgrower", "password": "long-secure-password",
    })
    assert login.status_code == 200
    assert login.json()["user"]["username"] == "testgrower"
    legacy_email_login = client.post("/api/auth/login", json={
        "email": "grower@example.com", "password": "long-secure-password",
    })
    assert legacy_email_login.status_code == 200


def test_land_planner_survival_and_low_rate_notifications():
    auth = register_user()
    h = headers(auth["access_token"])
    land = client.post("/api/lands", headers=h, json={
        "landowner_name": "Test Grower", "village": "Greenfield", "district": "Mysuru", "area_hectares": 1,
        "soil_type": "Red", "water_availability": "Seasonal", "condition": "Degraded", "description": "Test plot",
    })
    assert land.status_code == 201
    land_id = land.json()["id"]
    plan = client.post("/api/plans", headers=h, json={"land_id": land_id, "preferred_type": "Native mixed forest"})
    assert plan.status_code == 201
    assert plan.json()["sapling_count"] > 0
    record = client.post("/api/survival", headers=h, json={
        "land_id": land_id, "total_planted": 100, "living": 70, "unhealthy": 10, "dead": 20,
        "replacements": 5, "monitored_on": "2026-12-15", "remarks": "Dry weather",
    })
    assert record.status_code == 201 and record.json()["survival_rate"] == 70
    assert record.json()["replacements"] == 5
    notifications = client.get("/api/notifications", headers=h)
    assert len(notifications.json()) == 1
    assert "needs attention" in notifications.json()[0]["title"]


def test_plan_preview_uses_soil_and_water_without_saving():
    auth = register_user()
    h = headers(auth["access_token"])
    base = {"area_hectares": 1, "soil_type": "Red", "water_availability": "Seasonal"}
    seasonal = client.post("/api/plans/preview", headers=h, json=base)
    reliable = client.post("/api/plans/preview", headers=h, json={**base, "water_availability": "Reliable"})

    assert seasonal.status_code == reliable.status_code == 200
    assert "Tamarind" in seasonal.json()["species"]
    assert seasonal.json()["water_recommendation"] != reliable.json()["water_recommendation"]
    assert client.get("/api/plans", headers=h).json() == []


def test_maintenance_volunteer_project_join_and_ownership():
    auth = register_user()
    h = headers(auth["access_token"])
    other = client.post("/api/auth/register", json={
        "full_name": "Other Grower", "username": "othergrower", "email": "other@example.com",
        "phone": "+911234567891", "village": "Other", "district": "Mysuru", "password": "long-secure-password",
    }).json()
    land = client.post("/api/lands", headers=h, json={
        "landowner_name": "Test Grower", "village": "Greenfield", "district": "Mysuru", "area_hectares": 1,
        "soil_type": "Loamy", "water_availability": "Reliable", "condition": "Degraded",
    }).json()
    assert client.get(f"/api/lands/{land['id']}", headers=headers(other["access_token"])).status_code == 404
    task = client.post("/api/maintenance", headers=h, json={"land_id": land["id"], "task_name": "Watering", "due_date": "2026-12-20"})
    assert task.status_code == 201
    done = client.patch(f"/api/maintenance/{task.json()['id']}?status=completed", headers=h)
    assert done.status_code == 200 and done.json()["status"] == "completed"
    volunteer = client.post("/api/volunteers", json={"full_name":"Volunteer One","email":"vol@example.com","phone":"12345678","village":"Greenfield","district":"Mysuru","interest":"Planting","availability":"Weekends"})
    assert volunteer.status_code == 201


def test_survival_counts_must_match_and_expenses_are_user_owned():
    auth = register_user()
    h = headers(auth["access_token"])
    land = client.post("/api/lands", headers=h, json={
        "landowner_name": "Test Grower", "village": "Greenfield", "district": "Mysuru",
        "area_hectares": 1, "soil_type": "Loamy", "water_availability": "Reliable", "condition": "Degraded",
    }).json()
    invalid = client.post("/api/survival", headers=h, json={
        "land_id": land["id"], "total_planted": 100, "living": 60, "unhealthy": 10, "dead": 20,
        "monitored_on": "2026-12-15",
    })
    assert invalid.status_code == 422
    expense = client.post("/api/expenses", headers=h, json={
        "land_id": land["id"], "category": "Transport", "description": "Nursery pickup",
        "amount": 1250.50, "expense_date": "2026-12-15",
    })
    assert expense.status_code == 201
    listed = client.get("/api/expenses", headers=h)
    assert listed.status_code == 200 and listed.json()[0]["amount"] == 1250.5
    assert client.delete(f"/api/expenses/{expense.json()['id']}", headers=h).status_code == 204


def test_admin_api_and_project_registration():
    register_user()
    db = TestingSession()
    admin = User(full_name="Admin", username="secureadmin", email="admin@greentrack.org", phone="12345678", village="—", district="—", password_hash=hash_password("admin-long-password"), role="admin")
    db.add(admin); db.commit(); db.close()
    admin_login = client.post("/api/auth/admin-login", json={"email":"admin@greentrack.org","password":"admin-long-password"})
    assert admin_login.status_code == 200
    h = headers(admin_login.json()["access_token"])
    audit = client.get("/api/admin/logins", headers=h)
    assert audit.status_code == 200
    assert any(row["email"] == "admin@greentrack.org" and row["succeeded"] for row in audit.json())
    assert all("password" not in row and "token" not in row for row in audit.json())
    project = client.post("/api/admin/projects", headers=h, json={"title":"Community planting","description":"Native sapling planting day","location":"Greenfield","starts_on":"2026-12-20"})
    assert project.status_code == 201
    user_login = client.post("/api/auth/login", json={"email":"grower@example.com","password":"long-secure-password"}).json()
    user_headers = headers(user_login["access_token"])
    joined = client.post(f"/api/projects/{project.json()['id']}/join", headers=user_headers)
    assert joined.status_code == 201
    assert client.post(f"/api/projects/{project.json()['id']}/join", headers=user_headers).status_code == 409
    assert client.get("/api/admin/dashboard", headers=user_headers).status_code == 403


def test_observation_analysis_saves_results_and_notifies_user(monkeypatch):
    auth = register_user()
    h = headers(auth["access_token"])
    monkeypatch.setattr("app.main.analyze_plant_image", lambda _path: {
        "identified_common_name": "Neem",
        "identified_scientific_name": "Azadirachta indica",
        "possible_health_condition": "Possible leaf spot",
        "care_recommendation": "Request a local expert inspection.",
        "analysis_confidence": 0.82,
        "analysis_provider": "Plant.id",
        "analysis_status": "Possible issue — expert review",
        "notification_message": "Possible leaf spot flagged; seek expert review.",
    })
    uploaded = client.post("/api/uploads", headers=h, files={"file": ("leaf.jpg", b"test image", "image/jpeg")})
    assert uploaded.status_code == 200
    observation = client.post("/api/observations", headers=h, json={
        "plant_name": "Unknown", "observed_on": "2026-12-15", "image_path": uploaded.json()["url"],
    })
    assert observation.status_code == 201
    assert observation.json().get("identified_common_name") == "Neem", observation.json()
    assert observation.json()["analysis_status"] == "Possible issue — expert review"
    history = client.get("/api/observations", headers=h)
    assert history.status_code == 200 and history.json()[0]["identified_scientific_name"] == "Azadirachta indica"
    notifications = client.get("/api/notifications", headers=h)
    assert any("health check" in item["title"].lower() for item in notifications.json())


def test_bootstrap_configures_matching_account_as_admin(monkeypatch):
    register_user()
    monkeypatch.setattr("app.main.SessionLocal", TestingSession)
    monkeypatch.setenv("ADMIN_EMAIL", "grower@example.com")
    monkeypatch.setenv("ADMIN_PASSWORD", "replacement-secure-password")
    bootstrap_admin()
    admin_login = client.post("/api/auth/admin-login", json={
        "email": "grower@example.com", "password": "replacement-secure-password",
    })
    assert admin_login.status_code == 200
    assert admin_login.json()["user"]["role"] == "admin"


def test_password_change_invalidates_old_sessions():
    auth = register_user()
    changed = client.post("/api/auth/change-password", headers=headers(auth["access_token"]), json={
        "current_password": "long-secure-password",
        "new_password": "another-long-password",
    })
    assert changed.status_code == 200
    assert client.get("/api/auth/me", headers=headers(auth["access_token"])).status_code == 401
    login = client.post("/api/auth/login", json={
        "email": "grower@example.com", "password": "another-long-password",
    })
    assert login.status_code == 200


def test_forgot_password_sends_one_time_link_and_invalidates_sessions(monkeypatch):
    auth = register_user()
    monkeypatch.setenv("SMTP_HOST", "smtp.example.test")
    monkeypatch.setenv("SMTP_FROM", "noreply@example.test")
    monkeypatch.setenv("FRONTEND_URL", "https://greentrack.example")
    sent = []

    def fake_send(recipient, reset_url, _config):
        sent.append((recipient, reset_url))

    monkeypatch.setattr("app.main.send_password_reset_email", fake_send)
    response = client.post("/api/auth/forgot-password", json={"email": "grower@example.com"})
    assert response.status_code == 202
    assert response.json() == {"message": "If an account matches that email, a reset link has been sent."}
    assert sent[0][0] == "grower@example.com"
    token = parse_qs(urlparse(sent[0][1]).query)["token"][0]
    reset = client.post("/api/auth/reset-password", json={
        "token": token, "password": "brand-new-long-password",
    })
    assert reset.status_code == 200
    assert client.post("/api/auth/reset-password", json={
        "token": token, "password": "second-new-long-password",
    }).status_code == 400
    assert client.get("/api/auth/me", headers=headers(auth["access_token"])).status_code == 401
    assert client.post("/api/auth/login", json={
        "email": "grower@example.com", "password": "brand-new-long-password",
    }).status_code == 200


def test_forgot_password_response_does_not_disclose_unknown_email(monkeypatch):
    register_user()
    monkeypatch.setenv("SMTP_HOST", "smtp.example.test")
    monkeypatch.setenv("SMTP_FROM", "noreply@example.test")
    monkeypatch.setattr("app.main.send_password_reset_email", lambda *_args: None)
    known = client.post("/api/auth/forgot-password", json={"email": "grower@example.com"})
    unknown = client.post("/api/auth/forgot-password", json={"email": "missing@example.com"})
    assert known.status_code == unknown.status_code == 202
    assert known.json() == unknown.json()

def test_forgot_password_requires_mail_configuration(monkeypatch):
    monkeypatch.delenv("SMTP_HOST", raising=False)
    monkeypatch.delenv("SMTP_FROM", raising=False)
    monkeypatch.delenv("SMTP_USERNAME", raising=False)
    response = client.post("/api/auth/forgot-password", json={"email": "grower@example.com"})
    assert response.status_code == 503
    assert "not configured" in response.json()["detail"].lower()


def test_offline_tree_analyzer_screens_symptoms_without_image():
    auth = register_user()
    response = client.post("/api/observations", headers=headers(auth["access_token"]), json={
        "plant_name": "Neem",
        "observed_on": "2026-12-15",
        "symptoms": ["wilting", "dry_soil"],
    })
    assert response.status_code == 201
    assert response.json()["symptoms"] == ["wilting", "dry_soil"]
    assert response.json()["analysis_provider"] == "GreenTrack symptom checklist"
    assert "water stress" in response.json()["possible_health_condition"].lower()
    assert client.get("/api/notifications", headers=headers(auth["access_token"])).json()[0]["title"] == "Tree health check needs attention"
    invalid = client.post("/api/observations", headers=headers(auth["access_token"]), json={
        "plant_name": "Neem",
        "observed_on": "2026-12-15",
        "symptoms": ["no_symptoms", "wilting"],
    })
    assert invalid.status_code == 422
