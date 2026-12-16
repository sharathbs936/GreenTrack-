import hashlib
import hmac
import json
import os
import secrets
import smtplib
import ssl
from datetime import date, datetime, timedelta, timezone
from email.message import EmailMessage
from pathlib import Path
from urllib.parse import quote
from uuid import uuid4
from fastapi import Depends, FastAPI, File, HTTPException, UploadFile, Request, Response
from io import BytesIO
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from sqlalchemy import func, inspect, or_, text
from . import models, schemas
from .auth import admin_user, current_user
from .database import Base, SessionLocal, engine, get_db
from .models import AdminActivity, DiseaseAnalysis, Event, Expense, Land, LoginActivity, MaintenanceTask, Notification, PasswordResetToken, Plant, PlantImage, PlantLocation, PlantObservation, PlantationPlan, Project, ProjectRegistration, SurvivalRecord, User, UserActivity, UserReport, Volunteer
from .plant_analyzer import analyze_observed_symptoms, analyze_plant_image
from .recommendations import build_plan
from .schemas import ChangePasswordInput, EventInput, ExpenseInput, ForgotPasswordInput, LandInput, LoginInput, ObservationInput, PlanInput, PlanPreviewInput, ProjectInput, RegisterInput, ResetPasswordInput, SurvivalInput, TaskInput, VolunteerInput
from .security import SECRET_KEY, create_access_token, hash_password, verify_password

Base.metadata.create_all(bind=engine)
app = FastAPI(title="GreenTrack API", version="1.0.0", description="Afforestation management and monitoring API")
origins = [origin.strip() for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if origin.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "uploads"))
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")


def migrate_plant_observation_columns():
    """Add analyzer result fields to existing demo databases without discarding observations."""
    if "plant_observations" not in inspect(engine).get_table_names():
        return
    existing = {column["name"] for column in inspect(engine).get_columns("plant_observations")}
    columns = {
        "identified_common_name": "VARCHAR(180)",
        "identified_scientific_name": "VARCHAR(180)",
        "possible_health_condition": "VARCHAR(500)",
        "care_recommendation": "TEXT",
        "analysis_confidence": "FLOAT",
        "analysis_provider": "VARCHAR(100)",
        "latitude": "FLOAT",
        "longitude": "FLOAT",
        "gps_accuracy": "FLOAT",
        "location_date": "DATETIME",
        "village": "VARCHAR(100)",
        "district": "VARCHAR(100)",
        "project_id": "INTEGER",
        "symptoms": "TEXT NOT NULL DEFAULT '[]'",
    }
    with engine.begin() as connection:
        for name, sql_type in columns.items():
            if name not in existing:
                connection.execute(text(f"ALTER TABLE plant_observations ADD COLUMN {name} {sql_type}"))


migrate_plant_observation_columns()


def migrate_login_activity_columns():
    if "login_activities" not in inspect(engine).get_table_names():
        return
    existing = {column["name"] for column in inspect(engine).get_columns("login_activities")}
    with engine.begin() as connection:
        if "event_type" not in existing:
            connection.execute(text("ALTER TABLE login_activities ADD COLUMN event_type VARCHAR(20) NOT NULL DEFAULT 'login'"))
        if "device_browser" not in existing:
            connection.execute(text("ALTER TABLE login_activities ADD COLUMN device_browser VARCHAR(255)"))


migrate_login_activity_columns()


def migrate_survival_replacements():
    if "survival_records" not in inspect(engine).get_table_names():
        return
    existing = {column["name"] for column in inspect(engine).get_columns("survival_records")}
    if "replacements" not in existing:
        with engine.begin() as connection:
            connection.execute(text("ALTER TABLE survival_records ADD COLUMN replacements INTEGER NOT NULL DEFAULT 0"))


migrate_survival_replacements()

def migrate_auth_columns():
    if "users" not in inspect(engine).get_table_names():
        return
    existing = {column["name"] for column in inspect(engine).get_columns("users")}
    if "password_version" not in existing:
        with engine.begin() as connection:
            connection.execute(text("ALTER TABLE users ADD COLUMN password_version INTEGER NOT NULL DEFAULT 0"))


migrate_auth_columns()


def user_land(db: Session, land_id: int, user_id: int) -> Land:
    land = db.query(Land).filter(Land.id == land_id, Land.owner_id == user_id).first()
    if not land:
        raise HTTPException(404, "Land record not found")
    return land


def public_user(user: User):
    return {"id": user.id, "full_name": user.full_name, "username": user.username, "email": user.email,
            "phone": user.phone, "village": user.village, "district": user.district, "role": user.role,
            "created_at": user.created_at}


def row_data(row):
    return {column.name: getattr(row, column.name) for column in row.__table__.columns}


def observation_data(row):
    data = row_data(row)
    try:
        data["symptoms"] = json.loads(row.symptoms or "[]")
    except (TypeError, json.JSONDecodeError):
        data["symptoms"] = []
    return data


def create_notification(db: Session, title: str, message: str, recipient_id: int | None = None, audience: str = "user"):
    db.add(Notification(title=title, message=message, recipient_id=recipient_id, audience=audience))


def password_reset_email_config():
    host = os.getenv("SMTP_HOST", "").strip()
    sender = os.getenv("SMTP_FROM", "").strip() or os.getenv("SMTP_USERNAME", "").strip()
    try:
        port = int(os.getenv("SMTP_PORT", "587"))
    except ValueError as exc:
        raise HTTPException(503, "Password recovery email is not configured correctly.") from exc
    if not host or not sender or not 1 <= port <= 65535:
        raise HTTPException(503, "Password recovery email is not configured. Contact the administrator.")
    return {
        "host": host,
        "port": port,
        "username": os.getenv("SMTP_USERNAME", "").strip(),
        "password": os.getenv("SMTP_PASSWORD", ""),
        "sender": sender,
    }


def send_password_reset_email(recipient: str, reset_url: str, config: dict):
    message = EmailMessage()
    message["Subject"] = "Reset your GreenTrack password"
    message["From"] = config["sender"]
    message["To"] = recipient
    message.set_content(
        "A password reset was requested for this email address. If you have a GreenTrack account, "
        "use the link below within 30 minutes. If you did not request this, you can ignore this message.\n\n"
        f"{reset_url}\n\n"
        "This link can only be used once. GreenTrack support will never ask you to share your password."
    )
    smtp_class = smtplib.SMTP_SSL if config["port"] == 465 else smtplib.SMTP
    with smtp_class(config["host"], config["port"], timeout=15) as smtp:
        if config["port"] != 465:
            smtp.starttls(context=ssl.create_default_context())
        if config["username"]:
            smtp.login(config["username"], config["password"])
        smtp.send_message(message)


def private_digest(value: str) -> str:
    if len(SECRET_KEY) < 32:
        raise HTTPException(503, "Password recovery is not available until the API signing secret is configured.")
    return hmac.new(SECRET_KEY.encode(), value.encode(), hashlib.sha256).hexdigest()


def log_admin(db: Session, admin: User, action: str, detail: str = ""):
    db.add(AdminActivity(admin_id=admin.id, action=action, detail=detail))


def log_login(db: Session, email: str, role: str, succeeded: bool, user_id: int | None = None, device_browser: str | None = None, event_type: str = "login"):
    # Never store passwords, tokens, or request bodies in the login audit trail.
    db.add(LoginActivity(user_id=user_id, email=email.lower(), role=role, succeeded=succeeded,
                         device_browser=(device_browser or "")[:255], event_type=event_type))


def latest_records(db: Session, owner_id: int):
    lands = db.query(Land).filter(Land.owner_id == owner_id).all()
    records = []
    for land in lands:
        record = db.query(SurvivalRecord).filter(SurvivalRecord.land_id == land.id).order_by(SurvivalRecord.monitored_on.desc(), SurvivalRecord.id.desc()).first()
        if record:
            records.append(record)
    return lands, records


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "GreenTrack API"}


@app.post("/api/auth/register", status_code=201)
def register(payload: RegisterInput, db: Session = Depends(get_db)):
    if db.query(User).filter((User.email == payload.email.lower()) | (User.username == payload.username)).first():
        raise HTTPException(409, "Email or username is already registered")
    user_data = payload.model_dump(exclude={"password"})
    user_data["email"] = payload.email.lower()
    user = User(**user_data, password_hash=hash_password(payload.password), role="user")
    db.add(user); db.commit(); db.refresh(user)
    return {"user": public_user(user), "access_token": create_access_token(user.id, user.role, user.password_version), "token_type": "bearer"}


@app.post("/api/auth/login")
def login(payload: LoginInput, request: Request, db: Session = Depends(get_db)):
    identifier = payload.identifier.strip().lower()
    user = db.query(User).filter(or_(func.lower(User.email) == identifier, func.lower(User.username) == identifier)).first()
    if not user or not verify_password(payload.password, user.password_hash):
        log_login(db, identifier, user.role if user else "unknown", False, user.id if user else None,
                  request.headers.get("user-agent"))
        db.commit()
        raise HTTPException(401, "Incorrect username/email or password")
    log_login(db, user.email, user.role, True, user.id, request.headers.get("user-agent"))
    db.commit()
    return {"user": public_user(user), "access_token": create_access_token(user.id, user.role, user.password_version), "token_type": "bearer"}


@app.get("/api/auth/me")
def me(user: User = Depends(current_user)):
    return public_user(user)


@app.post("/api/auth/logout")
def logout(request: Request, db: Session = Depends(get_db), user: User = Depends(current_user)):
    db.add(LoginActivity(user_id=user.id, email=user.email.lower(), role=user.role, succeeded=True,
                         event_type="logout", device_browser=(request.headers.get("user-agent") or "")[:255]))
    db.add(UserActivity(user_id=user.id, event_type="logout",
                        device_browser=(request.headers.get("user-agent") or "")[:255]))
    db.commit()
    return {"logged_out": True}


@app.post("/api/auth/admin-login")
def admin_login(payload: LoginInput, request: Request, db: Session = Depends(get_db)):
    identifier = payload.identifier.strip().lower()
    user = db.query(User).filter(or_(func.lower(User.email) == identifier, func.lower(User.username) == identifier)).first()
    if not user or user.role != "admin" or not verify_password(payload.password, user.password_hash):
        log_login(db, identifier, user.role if user else "unknown", False, user.id if user else None,
                  request.headers.get("user-agent"))
        db.commit()
        raise HTTPException(401, "Invalid administrator credentials")
    log_login(db, user.email, "admin", True, user.id, request.headers.get("user-agent"))
    log_admin(db, user, "Administrator login")
    db.commit()
    return {"user": public_user(user), "access_token": create_access_token(user.id, user.role, user.password_version), "token_type": "bearer"}


@app.post("/api/auth/forgot-password", status_code=202)
def forgot_password(payload: ForgotPasswordInput, request: Request, db: Session = Depends(get_db)):
    smtp_config = password_reset_email_config()
    email = str(payload.email).strip().lower()
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    email_digest = private_digest(f"email:{email}")
    requester_digest = private_digest(f"requester:{request.client.host if request.client else 'unknown'}")
    cutoff = now - timedelta(hours=1)
    recent_email_requests = db.query(PasswordResetToken).filter(
        PasswordResetToken.email_digest == email_digest,
        PasswordResetToken.created_at >= cutoff,
    ).count()
    recent_ip_requests = db.query(PasswordResetToken).filter(
        PasswordResetToken.requester_digest == requester_digest,
        PasswordResetToken.created_at >= cutoff,
    ).count()
    if recent_email_requests >= 5 or recent_ip_requests >= 30:
        db.add(PasswordResetToken(email_digest=email_digest, requester_digest=requester_digest, created_at=now))
        db.commit()
        return {"message": "If an account matches that email, a reset link has been sent."}

    user = db.query(User).filter(func.lower(User.email) == email).first()
    reset_token = secrets.token_urlsafe(32)
    reset_record = PasswordResetToken(
        user_id=user.id if user else None,
        email_digest=email_digest,
        requester_digest=requester_digest,
        token_digest=private_digest(f"token:{reset_token}") if user else None,
        expires_at=now + timedelta(minutes=30) if user else None,
        created_at=now,
    )
    if user:
        db.query(PasswordResetToken).filter(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.used_at.is_(None),
        ).update({"used_at": now}, synchronize_session=False)
    db.add(reset_record)
    db.commit()

    frontend_url = os.getenv("FRONTEND_URL", "https://sharathbs936.github.io/GreenTrack-").strip().rstrip("/")
    reset_url = f"{frontend_url}/reset-password?token={quote(reset_token, safe='')}"
    try:
        send_password_reset_email(email, reset_url, smtp_config)
    except (OSError, smtplib.SMTPException, ValueError):
        if user:
            reset_record.used_at = datetime.now(timezone.utc).replace(tzinfo=None)
            db.commit()
        raise HTTPException(503, "Password reset email could not be sent. Please try again later.")
    return {"message": "If an account matches that email, a reset link has been sent."}


@app.post("/api/auth/reset-password")
def reset_password(payload: ResetPasswordInput, db: Session = Depends(get_db)):
    token_digest = private_digest(f"token:{payload.token}")
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    reset_record = db.query(PasswordResetToken).filter(
        PasswordResetToken.token_digest == token_digest,
        PasswordResetToken.used_at.is_(None),
        PasswordResetToken.expires_at > now,
    ).first()
    if not reset_record:
        raise HTTPException(400, "This password reset link is invalid or has expired. Request a new one.")
    user = db.query(User).filter(User.id == reset_record.user_id).first()
    if not user:
        raise HTTPException(400, "This password reset link is invalid or has expired. Request a new one.")
    user.password_hash = hash_password(payload.password)
    user.password_version += 1
    db.query(PasswordResetToken).filter(
        PasswordResetToken.user_id == user.id,
        PasswordResetToken.used_at.is_(None),
    ).update({"used_at": now}, synchronize_session=False)
    db.commit()
    return {"password_reset": True}


@app.post("/api/auth/change-password")
def change_password(payload: ChangePasswordInput, db: Session = Depends(get_db), user: User = Depends(current_user)):
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(400, "Current password is incorrect.")
    user.password_hash = hash_password(payload.new_password)
    user.password_version += 1
    db.query(PasswordResetToken).filter(
        PasswordResetToken.user_id == user.id,
        PasswordResetToken.used_at.is_(None),
    ).update({"used_at": datetime.now(timezone.utc).replace(tzinfo=None)}, synchronize_session=False)
    db.commit()
    return {"password_changed": True}


@app.get("/api/dashboard")
def dashboard(db: Session = Depends(get_db), user: User = Depends(current_user)):
    lands, records = latest_records(db, user.id)
    total = sum(row.total_planted for row in records)
    living = sum(row.living for row in records)
    unhealthy = sum(row.unhealthy for row in records)
    dead = sum(row.dead for row in records)
    rate = round(living / total * 100, 1) if total else 0
    tasks = db.query(MaintenanceTask).join(Land).filter(Land.owner_id == user.id, MaintenanceTask.status == "pending").all()
    upcoming = [task for task in tasks if task.due_date >= date.today()]
    completed_maintenance = db.query(MaintenanceTask).join(Land).filter(
        Land.owner_id == user.id, MaintenanceTask.status == "completed"
    ).count()
    projects = db.query(Project).filter(Project.status == "active").count()
    history = db.query(SurvivalRecord).join(Land).filter(Land.owner_id == user.id).order_by(SurvivalRecord.monitored_on.asc()).all()
    return {"total_land_hectares": round(sum(land.area_hectares for land in lands), 2), "land_count": len(lands),
            "total_saplings": total, "living_saplings": living, "unhealthy_saplings": unhealthy, "dead_saplings": dead,
            "survival_rate": rate, "upcoming_maintenance": len(upcoming), "completed_maintenance": completed_maintenance, "active_projects": projects,
            "survival_history": [{"date": item.monitored_on.isoformat(), "rate": item.survival_rate, "living": item.living, "total": item.total_planted} for item in history],
            "recent_lands": [{"id": land.id, "village": land.village, "district": land.district, "area_hectares": land.area_hectares, "condition": land.condition} for land in lands[-5:]],
            "warning": rate < 80 and total > 0}


@app.get("/api/lands")
def list_lands(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return db.query(Land).filter(Land.owner_id == user.id).order_by(Land.created_at.desc()).all()


@app.post("/api/lands", status_code=201)
def add_land(payload: LandInput, db: Session = Depends(get_db), user: User = Depends(current_user)):
    land = Land(**payload.model_dump(), owner_id=user.id)
    db.add(land); db.commit(); db.refresh(land)
    return land


@app.get("/api/lands/{land_id}")
def get_land(land_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    return user_land(db, land_id, user.id)


@app.put("/api/lands/{land_id}")
def update_land(land_id: int, payload: LandInput, db: Session = Depends(get_db), user: User = Depends(current_user)):
    land = user_land(db, land_id, user.id)
    for key, value in payload.model_dump().items(): setattr(land, key, value)
    db.commit(); db.refresh(land)
    return land


@app.delete("/api/lands/{land_id}", status_code=204)
def delete_land(land_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    land = user_land(db, land_id, user.id)
    db.delete(land); db.commit()


@app.post("/api/plans/preview")
def preview_plan(payload: PlanPreviewInput, _user: User = Depends(current_user)):
    suggestions = build_plan(payload.area_hectares, payload.soil_type, payload.water_availability, payload.preferred_type)
    return {**suggestions, "species": ", ".join(suggestions["species"]), "species_list": suggestions["species"]}


@app.post("/api/plans", status_code=201)
def create_plan(payload: PlanInput, db: Session = Depends(get_db), user: User = Depends(current_user)):
    land = user_land(db, payload.land_id, user.id)
    suggestions = build_plan(land.area_hectares, land.soil_type, land.water_availability, payload.preferred_type)
    plan = PlantationPlan(land_id=land.id, preferred_type=payload.preferred_type, species=", ".join(suggestions["species"]),
        sapling_count=suggestions["sapling_count"], spacing_meters=suggestions["spacing_meters"], water_recommendation=suggestions["water_recommendation"],
        layout_rows=suggestions["layout_rows"], layout_columns=suggestions["layout_columns"], recommendations=suggestions["recommendations"])
    db.add(plan); db.commit(); db.refresh(plan)
    return {**row_data(plan), "species_list": suggestions["species"]}


@app.get("/api/plans")
def list_plans(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return db.query(PlantationPlan).join(Land).filter(Land.owner_id == user.id).order_by(PlantationPlan.created_at.desc()).all()


@app.post("/api/survival", status_code=201)
def add_survival(payload: SurvivalInput, db: Session = Depends(get_db), user: User = Depends(current_user)):
    land = user_land(db, payload.land_id, user.id)
    if payload.plan_id and not db.query(PlantationPlan).filter(PlantationPlan.id == payload.plan_id, PlantationPlan.land_id == land.id).first():
        raise HTTPException(404, "Plantation plan not found for this land")
    rate = round(payload.living / payload.total_planted * 100, 2)
    record = SurvivalRecord(**payload.model_dump(), survival_rate=rate)
    db.add(record)
    if rate < 80:
        create_notification(db, "Survival rate needs attention", f"{land.village}: {rate:.1f}% survival recorded. Consider reviewing watering and plant health.", user.id, "user")
        create_notification(db, "Low survival alert", f"User {user.full_name} recorded {rate:.1f}% survival at {land.village}, {land.district}.", None, "admin")
    db.commit(); db.refresh(record)
    return record


@app.get("/api/survival")
def list_survival(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return db.query(SurvivalRecord).join(Land).filter(Land.owner_id == user.id).order_by(SurvivalRecord.monitored_on.desc()).all()


@app.get("/api/maintenance")
def list_tasks(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return db.query(MaintenanceTask).join(Land).filter(Land.owner_id == user.id).order_by(MaintenanceTask.due_date.asc()).all()


@app.post("/api/maintenance", status_code=201)
def add_task(payload: TaskInput, db: Session = Depends(get_db), user: User = Depends(current_user)):
    user_land(db, payload.land_id, user.id)
    task = MaintenanceTask(**payload.model_dump())
    db.add(task); db.commit(); db.refresh(task)
    return task


@app.patch("/api/maintenance/{task_id}")
def set_task_status(task_id: int, status: str, db: Session = Depends(get_db), user: User = Depends(current_user)):
    if status not in {"pending", "completed"}:
        raise HTTPException(422, "Status must be pending or completed")
    task = db.query(MaintenanceTask).join(Land).filter(MaintenanceTask.id == task_id, Land.owner_id == user.id).first()
    if not task: raise HTTPException(404, "Maintenance task not found")
    task.status = status
    task.completed_on = date.today() if status == "completed" else None
    db.commit(); db.refresh(task)
    return task


@app.get("/api/expenses")
def list_expenses(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return db.query(Expense).filter(Expense.owner_id == user.id).order_by(Expense.expense_date.desc()).all()


@app.post("/api/expenses", status_code=201)
def add_expense(payload: ExpenseInput, db: Session = Depends(get_db), user: User = Depends(current_user)):
    if payload.land_id:
        user_land(db, payload.land_id, user.id)
    if payload.project_id and not db.query(Project).filter(Project.id == payload.project_id).first():
        raise HTTPException(404, "Project not found")
    expense = Expense(**payload.model_dump(), owner_id=user.id)
    db.add(expense); db.commit(); db.refresh(expense)
    return expense


@app.delete("/api/expenses/{expense_id}", status_code=204)
def delete_expense(expense_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    expense = db.query(Expense).filter(Expense.id == expense_id, Expense.owner_id == user.id).first()
    if not expense:
        raise HTTPException(404, "Expense not found")
    db.delete(expense); db.commit()


@app.get("/api/projects")
def list_projects(db: Session = Depends(get_db), user: User = Depends(current_user)):
    projects = db.query(Project).order_by(Project.starts_on.asc()).all()
    joined = {row.project_id for row in db.query(ProjectRegistration).filter(ProjectRegistration.user_id == user.id).all()}
    return [{**row_data(project), "joined": project.id in joined, "registration_count": db.query(ProjectRegistration).filter(ProjectRegistration.project_id == project.id).count()} for project in projects]


@app.post("/api/projects/{project_id}/join", status_code=201)
def join_project(project_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    if not db.query(Project).filter(Project.id == project_id).first(): raise HTTPException(404, "Project not found")
    if db.query(ProjectRegistration).filter_by(project_id=project_id, user_id=user.id).first():
        raise HTTPException(409, "Already registered for this project")
    registration = ProjectRegistration(project_id=project_id, user_id=user.id)
    db.add(registration); db.commit(); db.refresh(registration)
    return {"registered": True, "id": registration.id}


@app.get("/api/events")
def list_events(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return db.query(Event).order_by(Event.event_date.asc()).all()


@app.post("/api/volunteers", status_code=201)
def add_volunteer(payload: VolunteerInput, db: Session = Depends(get_db)):
    volunteer_data = payload.model_dump()
    volunteer_data["email"] = payload.email.lower()
    volunteer = Volunteer(**volunteer_data)
    db.add(volunteer); db.commit(); db.refresh(volunteer)
    create_notification(db, "New volunteer registration", f"{volunteer.full_name} registered from {volunteer.village}, {volunteer.district}.", None, "admin")
    db.commit()
    return {"id": volunteer.id, "status": "received"}


@app.get("/api/notifications")
def list_notifications(db: Session = Depends(get_db), user: User = Depends(current_user)):
    query = db.query(Notification)
    if user.role == "admin": query = query.filter(Notification.audience == "admin")
    else: query = query.filter(Notification.audience == "user", or_(Notification.recipient_id == user.id, Notification.recipient_id.is_(None)))
    return query.order_by(Notification.created_at.desc()).limit(100).all()


@app.patch("/api/notifications/{notification_id}/read")
def mark_notification_read(notification_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    query = db.query(Notification).filter(Notification.id == notification_id)
    query = query.filter(Notification.audience == ("admin" if user.role == "admin" else "user"))
    if user.role != "admin": query = query.filter(or_(Notification.recipient_id == user.id, Notification.recipient_id.is_(None)))
    item = query.first()
    if not item: raise HTTPException(404, "Notification not found")
    item.read = True; db.commit()
    return {"read": True}


@app.post("/api/observations", status_code=201)
def add_observation(payload: ObservationInput, db: Session = Depends(get_db), user: User = Depends(current_user)):
    if payload.land_id: user_land(db, payload.land_id, user.id)
    if payload.project_id and not db.query(Project).filter(Project.id == payload.project_id).first():
        raise HTTPException(404, "Project not found")
    values = payload.model_dump()
    values["symptoms"] = json.dumps(payload.symptoms)
    values["location_date"] = datetime.combine(payload.observed_on, datetime.min.time())
    analysis = analyze_observed_symptoms(payload.symptoms)
    if payload.image_path:
        filename = Path(payload.image_path).name
        if payload.image_path != f"/uploads/{filename}" or not filename.startswith(f"user-{user.id}-") or Path(filename).suffix.lower() not in {".jpg", ".png", ".webp"}:
            raise HTTPException(400, "Observation image must be uploaded by this account first")
        image_file = (UPLOAD_DIR / filename).resolve()
        if image_file.parent != UPLOAD_DIR.resolve() or not image_file.is_file():
            raise HTTPException(400, "Uploaded observation image was not found")
        provider_analysis = analyze_plant_image(image_file)
        if provider_analysis:
            analysis = provider_analysis
    if analysis:
        values.update({key: analysis.get(key) for key in (
            "identified_common_name", "identified_scientific_name", "possible_health_condition",
            "care_recommendation", "analysis_confidence", "analysis_provider",
        )})
        values["analysis_status"] = analysis["analysis_status"]
    observation = PlantObservation(**values, owner_id=user.id)
    db.add(observation); db.flush()
    if payload.latitude is not None or payload.longitude is not None or payload.village or payload.district:
        db.add(PlantLocation(owner_id=user.id, land_id=payload.land_id, project_id=payload.project_id,
                             observation_id=observation.id, latitude=payload.latitude, longitude=payload.longitude,
                             gps_accuracy=payload.gps_accuracy, location_date=datetime.combine(payload.observed_on, datetime.min.time()),
                             village=payload.village or None, district=payload.district or None))
    image = None
    if payload.image_path:
        filename = Path(payload.image_path).name
        image = PlantImage(owner_id=user.id, land_id=payload.land_id, project_id=payload.project_id,
                           observation_id=observation.id, image_path=f"/uploads/{filename}",
                           photographed_on=payload.observed_on,
                           health_status=observation.analysis_status,
                           latitude=payload.latitude, longitude=payload.longitude)
        db.add(image); db.flush()
    if analysis:
        disease = DiseaseAnalysis(owner_id=user.id, observation_id=observation.id,
                                  provider=analysis.get("analysis_provider") or "GreenTrack field checklist",
                                  common_name=analysis.get("identified_common_name"),
                                  scientific_name=analysis.get("identified_scientific_name"),
                                  possible_disease=analysis.get("possible_health_condition"),
                                  health_status=analysis.get("analysis_status") or "Uncertain",
                                  care_instructions=analysis.get("care_recommendation"),
                                  confidence=analysis.get("analysis_confidence"))
        db.add(disease); db.flush()
        if image:
            image.analysis_report_id = disease.id
    db.commit(); db.refresh(observation)
    if analysis and analysis.get("notification_message"):
        title = "Tree health check needs attention"
        create_notification(db, title, analysis["notification_message"], user.id, "user")
        create_notification(db, title, f"{user.full_name} ({user.village}, {user.district}): {analysis['notification_message']}", None, "admin")
        db.commit()
    return observation_data(observation)


@app.get("/api/observations")
def list_observations(db: Session = Depends(get_db), user: User = Depends(current_user)):
    rows = db.query(PlantObservation).filter(PlantObservation.owner_id == user.id).order_by(PlantObservation.observed_on.desc()).all()
    return [observation_data(row) for row in rows]


@app.post("/api/uploads")
def upload_image(file: UploadFile = File(...), user: User = Depends(current_user)):
    allowed = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
    if file.content_type not in allowed: raise HTTPException(415, "Upload a JPEG, PNG or WebP image")
    content = file.file.read(5 * 1024 * 1024 + 1)
    if len(content) > 5 * 1024 * 1024: raise HTTPException(413, "Images must be 5 MB or smaller")
    filename = f"user-{user.id}-{uuid4().hex}{allowed[file.content_type]}"
    (UPLOAD_DIR / filename).write_bytes(content)
    return {"url": f"/uploads/{filename}", "storage": "local"}


@app.get("/api/plant-locations")
def plant_locations(db: Session = Depends(get_db), user: User = Depends(current_user)):
    rows = db.query(PlantLocation).filter(PlantLocation.owner_id == user.id).order_by(PlantLocation.location_date.desc()).all()
    return [row_data(row) for row in rows]


@app.get("/api/photo-gallery")
def photo_gallery(db: Session = Depends(get_db), user: User = Depends(current_user)):
    rows = db.query(PlantImage).filter(PlantImage.owner_id == user.id).order_by(PlantImage.photographed_on.desc()).all()
    return [row_data(row) for row in rows]


@app.get("/api/reports/personal")
def personal_report(db: Session = Depends(get_db), user: User = Depends(current_user)):
    lands = db.query(Land).filter(Land.owner_id == user.id).all()
    land_ids = [land.id for land in lands]
    records = db.query(SurvivalRecord).filter(SurvivalRecord.land_id.in_(land_ids)).all() if land_ids else []
    observations = db.query(PlantObservation).filter(PlantObservation.owner_id == user.id).all()
    tasks = db.query(MaintenanceTask).join(Land).filter(Land.owner_id == user.id).all()
    registrations = db.query(ProjectRegistration).filter(ProjectRegistration.user_id == user.id).count()
    expenses = db.query(Expense).filter(Expense.owner_id == user.id).all()
    total = sum(record.total_planted for record in records)
    living = sum(record.living for record in records)
    unhealthy = sum(record.unhealthy for record in records)
    dead = sum(record.dead for record in records)
    report = UserReport(owner_id=user.id, report_type="personal")
    db.add(report); db.commit()
    return {"id": report.id, "generated_at": report.created_at.isoformat(), "user": public_user(user),
            "lands": [row_data(land) for land in lands], "survival": {"total_planted": total, "living": living,
            "unhealthy": unhealthy, "dead": dead, "survival_percentage": round(living / total * 100, 1) if total else 0},
            "maintenance": [row_data(task) for task in tasks],
            "disease_analyses": [row_data(row) for row in observations],
            "project_participation": registrations,
            "expenses": [row_data(row) for row in expenses],
            "monitoring_dates": [row.monitored_on.isoformat() for row in records]}


@app.get("/api/reports/personal.pdf")
def personal_report_pdf(db: Session = Depends(get_db), user: User = Depends(current_user)):
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas
    except ImportError:
        raise HTTPException(503, "PDF generation is not configured on the server")
    lands = db.query(Land).filter(Land.owner_id == user.id).all()
    records = db.query(SurvivalRecord).join(Land).filter(Land.owner_id == user.id).all()
    observations = db.query(PlantObservation).filter(PlantObservation.owner_id == user.id).all()
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    pdf.setTitle(f"GreenTrack personal report - {user.full_name}")
    y = 800
    for line in (
        "GreenTrack Personal Restoration Report",
        f"User: {user.full_name} (@{user.username})",
        f"Email: {user.email}",
        f"Village/District: {user.village}, {user.district}",
        f"Registered land parcels: {len(lands)}",
        f"Registered restoration area: {sum(land.area_hectares for land in lands):.2f} hectares",
        f"Survival records: {len(records)}",
        f"Plant observations: {len(observations)}",
        f"Generated: {datetime.now(timezone.utc).isoformat()}",
        "Photo-based disease results are preliminary and require expert verification.",
    ):
        pdf.drawString(40, y, line[:110])
        y -= 22
    pdf.save()
    buffer.seek(0)
    db.add(UserReport(owner_id=user.id, report_type="pdf"))
    db.commit()
    return Response(content=buffer.getvalue(), media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="greentrack-user-{user.id}-report.pdf"'})


# Admin endpoints are server-side protected. Filtering can be added via query parameters as data volume grows.
@app.get("/api/admin/dashboard")
def admin_dashboard(db: Session = Depends(get_db), admin: User = Depends(admin_user)):
    total = db.query(func.sum(SurvivalRecord.total_planted)).scalar() or 0
    living = db.query(func.sum(SurvivalRecord.living)).scalar() or 0
    users = db.query(User).filter(User.role == "user").count()
    observations = db.query(PlantObservation).count()
    plants_needing_attention = db.query(PlantObservation).filter(
        or_(PlantObservation.analysis_status.ilike("%attention%"),
            PlantObservation.analysis_status.ilike("%possible%"),
            PlantObservation.analysis_status.ilike("%needs%"))).count()
    return {"registered_users": db.query(User).filter(User.role == "user").count(), "registered_land": db.query(func.sum(Land.area_hectares)).scalar() or 0,
            "total_planted": total, "living_saplings": living, "survival_rate": round(living / total * 100, 1) if total else 0,
            "volunteers": db.query(Volunteer).count(), "active_projects": db.query(Project).filter(Project.status == "active").count(),
            "pending_maintenance": db.query(MaintenanceTask).filter(MaintenanceTask.status == "pending").count(),
            "active_users": db.query(LoginActivity.user_id).filter(LoginActivity.succeeded == True).distinct().count(),
            "total_login_events": db.query(LoginActivity).filter(LoginActivity.event_type == "login").count(),
            "failed_login_events": db.query(LoginActivity).filter(LoginActivity.succeeded == False).count(),
            "total_plants_monitored": observations,
            "total_plant_photos": db.query(PlantImage).count(),
            "disease_analysis_records": db.query(DiseaseAnalysis).count(),
            "plants_needing_attention": plants_needing_attention,
            "reports_generated": db.query(UserReport).count(),
            "registered_land_count": db.query(Land).count()}


@app.get("/api/admin/users")
def admin_users(db: Session = Depends(get_db), admin: User = Depends(admin_user)):
    return [public_user(row) for row in db.query(User).order_by(User.created_at.desc()).all()]


@app.get("/api/admin/users/{user_id}/profile")
def admin_user_profile(user_id: int, db: Session = Depends(get_db), admin: User = Depends(admin_user)):
    selected = db.query(User).filter(User.id == user_id).first()
    if not selected:
        raise HTTPException(404, "User not found")
    lands = db.query(Land).filter(Land.owner_id == user_id).all()
    land_ids = [land.id for land in lands]
    plans = db.query(PlantationPlan).filter(PlantationPlan.land_id.in_(land_ids)).all() if land_ids else []
    survival = db.query(SurvivalRecord).filter(SurvivalRecord.land_id.in_(land_ids)).all() if land_ids else []
    tasks = db.query(MaintenanceTask).join(Land).filter(Land.owner_id == user_id).all()
    observations = db.query(PlantObservation).filter(PlantObservation.owner_id == user_id).all()
    locations = db.query(PlantLocation).filter(PlantLocation.owner_id == user_id).all()
    logins = db.query(LoginActivity).filter(LoginActivity.user_id == user_id).order_by(LoginActivity.created_at.desc()).limit(500).all()
    activities = db.query(UserActivity).filter(UserActivity.user_id == user_id).order_by(UserActivity.created_at.desc()).limit(500).all()
    registrations = db.query(ProjectRegistration).filter(ProjectRegistration.user_id == user_id).all()
    return {"user": public_user(selected), "lands": [row_data(row) for row in lands],
            "plans": [row_data(row) for row in plans], "survival": [row_data(row) for row in survival],
            "maintenance": [row_data(row) for row in tasks], "observations": [row_data(row) for row in observations],
            "locations": [row_data(row) for row in locations], "logins": [row_data(row) for row in logins],
            "activities": [row_data(row) for row in activities],
            "projects": [{"project_id": row.project_id, "registered_at": row.registered_at.isoformat()} for row in registrations],
            "reports": [row_data(row) for row in db.query(UserReport).filter(UserReport.owner_id == user_id).order_by(UserReport.created_at.desc()).all()]}


@app.get("/api/admin/lands")
def admin_lands(db: Session = Depends(get_db), admin: User = Depends(admin_user)):
    return db.query(Land).order_by(Land.created_at.desc()).all()


@app.get("/api/admin/plans")
def admin_plans(db: Session = Depends(get_db), admin: User = Depends(admin_user)):
    return db.query(PlantationPlan).order_by(PlantationPlan.created_at.desc()).all()


@app.get("/api/admin/survival")
def admin_survival(db: Session = Depends(get_db), admin: User = Depends(admin_user)):
    return db.query(SurvivalRecord).order_by(SurvivalRecord.monitored_on.desc()).all()


@app.get("/api/admin/maintenance")
def admin_maintenance(db: Session = Depends(get_db), admin: User = Depends(admin_user)):
    return db.query(MaintenanceTask).order_by(MaintenanceTask.due_date.asc()).all()


@app.get("/api/admin/volunteers")
def admin_volunteers(db: Session = Depends(get_db), admin: User = Depends(admin_user)):
    return db.query(Volunteer).order_by(Volunteer.created_at.desc()).all()


@app.get("/api/admin/observations")
def admin_observations(db: Session = Depends(get_db), admin: User = Depends(admin_user)):
    rows = db.query(PlantObservation).order_by(PlantObservation.observed_on.desc()).all()
    return [row_data(row) for row in rows]


@app.get("/api/admin/expenses")
def admin_expenses(db: Session = Depends(get_db), admin: User = Depends(admin_user)):
    return db.query(Expense).order_by(Expense.expense_date.desc()).all()


@app.get("/api/admin/activity")
def admin_activity(db: Session = Depends(get_db), admin: User = Depends(admin_user)):
    return db.query(AdminActivity).order_by(AdminActivity.created_at.desc()).limit(200).all()


@app.get("/api/admin/logins")
def admin_logins(db: Session = Depends(get_db), admin: User = Depends(admin_user)):
    rows = db.query(LoginActivity).order_by(LoginActivity.created_at.desc()).limit(500).all()
    return [row_data(row) for row in rows]


@app.post("/api/admin/projects", status_code=201)
def admin_create_project(payload: ProjectInput, db: Session = Depends(get_db), admin: User = Depends(admin_user)):
    project = Project(**payload.model_dump()); db.add(project); db.flush(); log_admin(db, admin, "Created project", project.title); db.commit(); db.refresh(project)
    create_notification(db, "New restoration project", f"A new project is open: {project.title}", None, "user"); db.commit()
    return row_data(project)


@app.put("/api/admin/projects/{project_id}")
def admin_update_project(project_id: int, payload: ProjectInput, db: Session = Depends(get_db), admin: User = Depends(admin_user)):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project: raise HTTPException(404, "Project not found")
    for key, value in payload.model_dump().items(): setattr(project, key, value)
    log_admin(db, admin, "Updated project", project.title); db.commit(); db.refresh(project); return row_data(project)


@app.delete("/api/admin/projects/{project_id}", status_code=204)
def admin_delete_project(project_id: int, db: Session = Depends(get_db), admin: User = Depends(admin_user)):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project: raise HTTPException(404, "Project not found")
    log_admin(db, admin, "Deleted project", project.title); db.delete(project); db.commit()


@app.post("/api/admin/events", status_code=201)
def admin_create_event(payload: EventInput, db: Session = Depends(get_db), admin: User = Depends(admin_user)):
    event = Event(**payload.model_dump()); db.add(event); log_admin(db, admin, "Created event", event.title); db.commit(); db.refresh(event); return row_data(event)


@app.get("/api/admin/registrations")
def admin_registrations(db: Session = Depends(get_db), admin: User = Depends(admin_user)):
    rows = db.query(ProjectRegistration).all()
    return [{"id": row.id, "project": db.query(Project).filter(Project.id == row.project_id).first().title,
             "user": db.query(User).filter(User.id == row.user_id).first().full_name, "registered_at": row.registered_at} for row in rows]


@app.get("/api/admin/reports")
def admin_reports(db: Session = Depends(get_db), admin: User = Depends(admin_user)):
    lands = db.query(Land).all()
    return {"lands": [{"village": land.village, "district": land.district, "hectares": land.area_hectares} for land in lands],
            "projects": db.query(Project).count(), "registrations": db.query(ProjectRegistration).count(),
            "completed_maintenance": db.query(MaintenanceTask).filter(MaintenanceTask.status == "completed").count(),
            "total_volunteers": db.query(Volunteer).count()}


def bootstrap_admin():
    email = os.getenv("ADMIN_EMAIL", "").strip().lower()
    password = os.getenv("ADMIN_PASSWORD", "")
    if not email and not password: return
    if not email or len(password) < 12:
        raise RuntimeError("Set both ADMIN_EMAIL and ADMIN_PASSWORD with an administrator password of at least 12 characters")
    db = SessionLocal()
    try:
        existing = db.query(User).filter(func.lower(User.email) == email).first()
        if existing:
            if existing.role == "admin":
                if os.getenv("ADMIN_PASSWORD_RESET", "").lower() in {"1", "true", "yes"}:
                    existing.password_hash = hash_password(password)
                    existing.password_version += 1
                    db.commit()
                return
            existing.role = "admin"
            existing.password_hash = hash_password(password)
            existing.password_version += 1
            db.commit()
            return
        username = email.split("@")[0][:55] + "_admin"
        if db.query(User).filter(User.username == username).first(): username = f"admin_{int(datetime.now(timezone.utc).timestamp())}"
        db.add(User(full_name="GreenTrack Administrator", username=username, email=email, phone="0000000000", village="—", district="—", password_hash=hash_password(password), role="admin"))
        db.commit()
    finally: db.close()

bootstrap_admin()
