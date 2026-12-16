from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, Date, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import relationship
from .database import Base

def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(120), nullable=False)
    username = Column(String(60), unique=True, index=True, nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    phone = Column(String(30), nullable=False)
    village = Column(String(100), nullable=False)
    district = Column(String(100), nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), default="user", nullable=False)
    password_version = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)
    lands = relationship("Land", back_populates="owner", cascade="all, delete-orphan")

class Land(Base):
    __tablename__ = "lands"
    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    landowner_name = Column(String(120), nullable=False)
    village = Column(String(100), nullable=False)
    district = Column(String(100), nullable=False)
    area_hectares = Column(Float, nullable=False)
    soil_type = Column(String(80), nullable=False)
    water_availability = Column(String(60), nullable=False)
    condition = Column(String(80), nullable=False)
    description = Column(Text, default="")
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    photo_path = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=utc_now, nullable=False)
    owner = relationship("User", back_populates="lands")
    plans = relationship("PlantationPlan", back_populates="land", cascade="all, delete-orphan")
    survival_records = relationship("SurvivalRecord", back_populates="land", cascade="all, delete-orphan")
    maintenance_tasks = relationship("MaintenanceTask", back_populates="land", cascade="all, delete-orphan")

class PlantationPlan(Base):
    __tablename__ = "plantation_plans"
    id = Column(Integer, primary_key=True, index=True)
    land_id = Column(Integer, ForeignKey("lands.id", ondelete="CASCADE"), nullable=False, index=True)
    preferred_type = Column(String(100), nullable=False)
    species = Column(String(500), nullable=False)
    sapling_count = Column(Integer, nullable=False)
    spacing_meters = Column(Float, nullable=False)
    water_recommendation = Column(Text, nullable=False)
    layout_rows = Column(Integer, nullable=False)
    layout_columns = Column(Integer, nullable=False)
    recommendations = Column(Text, default="")
    created_at = Column(DateTime, default=utc_now, nullable=False)
    land = relationship("Land", back_populates="plans")

class SurvivalRecord(Base):
    __tablename__ = "survival_records"
    id = Column(Integer, primary_key=True, index=True)
    land_id = Column(Integer, ForeignKey("lands.id", ondelete="CASCADE"), nullable=False, index=True)
    plan_id = Column(Integer, ForeignKey("plantation_plans.id", ondelete="SET NULL"), nullable=True)
    total_planted = Column(Integer, nullable=False)
    living = Column(Integer, nullable=False)
    unhealthy = Column(Integer, nullable=False)
    dead = Column(Integer, nullable=False)
    replacements = Column(Integer, nullable=False, default=0)
    survival_rate = Column(Float, nullable=False)
    monitored_on = Column(Date, nullable=False)
    remarks = Column(Text, default="")
    created_at = Column(DateTime, default=utc_now, nullable=False)
    land = relationship("Land", back_populates="survival_records")

class MaintenanceTask(Base):
    __tablename__ = "maintenance_tasks"
    id = Column(Integer, primary_key=True, index=True)
    land_id = Column(Integer, ForeignKey("lands.id", ondelete="CASCADE"), nullable=False, index=True)
    task_name = Column(String(120), nullable=False)
    description = Column(Text, default="")
    due_date = Column(Date, nullable=False)
    status = Column(String(20), default="pending", nullable=False)
    completed_on = Column(Date, nullable=True)
    created_at = Column(DateTime, default=utc_now, nullable=False)
    land = relationship("Land", back_populates="maintenance_tasks")

class PlantObservation(Base):
    __tablename__ = "plant_observations"
    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    land_id = Column(Integer, ForeignKey("lands.id", ondelete="SET NULL"), nullable=True)
    plant_name = Column(String(120), nullable=False)
    observed_on = Column(Date, nullable=False)
    image_path = Column(String(500), nullable=True)
    notes = Column(Text, default="")
    analysis_status = Column(String(80), default="Observation saved — no screening requested")
    symptoms = Column(Text, nullable=False, default="[]")
    identified_common_name = Column(String(180), nullable=True)
    identified_scientific_name = Column(String(180), nullable=True)
    possible_health_condition = Column(String(500), nullable=True)
    care_recommendation = Column(Text, nullable=True)
    analysis_confidence = Column(Float, nullable=True)
    analysis_provider = Column(String(100), nullable=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    gps_accuracy = Column(Float, nullable=True)
    location_date = Column(DateTime, nullable=True)
    village = Column(String(100), nullable=True)
    district = Column(String(100), nullable=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=utc_now, nullable=False)

class Plant(Base):
    __tablename__ = "plants"
    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    land_id = Column(Integer, ForeignKey("lands.id", ondelete="SET NULL"), nullable=True)
    name = Column(String(180), nullable=False)
    species = Column(String(180), nullable=True)
    health_status = Column(String(80), default="Uncertain", nullable=False)
    registered_on = Column(Date, nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)

class PlantImage(Base):
    __tablename__ = "plant_images"
    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    plant_id = Column(Integer, ForeignKey("plants.id", ondelete="SET NULL"), nullable=True)
    observation_id = Column(Integer, ForeignKey("plant_observations.id", ondelete="SET NULL"), nullable=True)
    land_id = Column(Integer, ForeignKey("lands.id", ondelete="SET NULL"), nullable=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="SET NULL"), nullable=True)
    image_path = Column(String(500), nullable=False)
    photographed_on = Column(Date, nullable=False)
    health_status = Column(String(80), nullable=True)
    analysis_report_id = Column(Integer, nullable=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    created_at = Column(DateTime, default=utc_now, nullable=False)

class DiseaseAnalysis(Base):
    __tablename__ = "disease_analyses"
    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    observation_id = Column(Integer, ForeignKey("plant_observations.id", ondelete="CASCADE"), nullable=False)
    provider = Column(String(100), nullable=False)
    common_name = Column(String(180), nullable=True)
    scientific_name = Column(String(180), nullable=True)
    possible_disease = Column(Text, nullable=True)
    symptoms = Column(Text, nullable=True)
    health_status = Column(String(180), nullable=False)
    causes = Column(Text, nullable=True)
    care_instructions = Column(Text, nullable=True)
    organic_treatment = Column(Text, nullable=True)
    prevention = Column(Text, nullable=True)
    monitoring_date = Column(Date, nullable=True)
    confidence = Column(Float, nullable=True)
    created_at = Column(DateTime, default=utc_now, nullable=False)

class PlantLocation(Base):
    __tablename__ = "plant_locations"
    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    plant_id = Column(Integer, ForeignKey("plants.id", ondelete="SET NULL"), nullable=True)
    land_id = Column(Integer, ForeignKey("lands.id", ondelete="SET NULL"), nullable=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="SET NULL"), nullable=True)
    observation_id = Column(Integer, ForeignKey("plant_observations.id", ondelete="SET NULL"), nullable=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    gps_accuracy = Column(Float, nullable=True)
    location_date = Column(DateTime, nullable=False, default=utc_now)
    village = Column(String(100), nullable=True)
    district = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=utc_now, nullable=False)

class UserReport(Base):
    __tablename__ = "user_reports"
    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    report_type = Column(String(30), nullable=False)
    period_start = Column(Date, nullable=True)
    period_end = Column(Date, nullable=True)
    land_id = Column(Integer, ForeignKey("lands.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=utc_now, nullable=False)

class UserActivity(Base):
    __tablename__ = "user_activities"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    event_type = Column(String(80), nullable=False)
    detail = Column(Text, default="")
    device_browser = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=utc_now, nullable=False)

class Project(Base):
    __tablename__ = "projects"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(180), nullable=False)
    description = Column(Text, nullable=False)
    location = Column(String(180), nullable=False)
    starts_on = Column(Date, nullable=False)
    ends_on = Column(Date, nullable=True)
    status = Column(String(30), default="active", nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)
    events = relationship("Event", back_populates="project", cascade="all, delete-orphan")

class Event(Base):
    __tablename__ = "events"
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=True)
    title = Column(String(180), nullable=False)
    description = Column(Text, default="")
    location = Column(String(180), nullable=False)
    event_date = Column(Date, nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)
    project = relationship("Project", back_populates="events")

class ProjectRegistration(Base):
    __tablename__ = "project_registrations"
    __table_args__ = (UniqueConstraint("project_id", "user_id", name="uq_project_user"),)
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    registered_at = Column(DateTime, default=utc_now, nullable=False)

class Volunteer(Base):
    __tablename__ = "volunteers"
    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(120), nullable=False)
    email = Column(String(255), nullable=False)
    phone = Column(String(30), nullable=False)
    village = Column(String(100), nullable=False)
    district = Column(String(100), nullable=False)
    interest = Column(String(180), nullable=False)
    availability = Column(String(180), nullable=False)
    status = Column(String(30), default="new", nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)

class Notification(Base):
    __tablename__ = "notifications"
    id = Column(Integer, primary_key=True, index=True)
    recipient_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    audience = Column(String(20), default="user", nullable=False)
    title = Column(String(180), nullable=False)
    message = Column(Text, nullable=False)
    read = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)

class AdminActivity(Base):
    __tablename__ = "admin_activities"
    id = Column(Integer, primary_key=True, index=True)
    admin_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    action = Column(String(180), nullable=False)
    detail = Column(Text, default="")
    created_at = Column(DateTime, default=utc_now, nullable=False)

class LoginActivity(Base):
    __tablename__ = "login_activities"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    email = Column(String(255), nullable=False, index=True)
    role = Column(String(20), nullable=False)
    succeeded = Column(Boolean, nullable=False)
    event_type = Column(String(20), default="login", nullable=False)
    device_browser = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=utc_now, nullable=False, index=True)

class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    email_digest = Column(String(64), nullable=False, index=True)
    requester_digest = Column(String(64), nullable=False, index=True)
    token_digest = Column(String(64), nullable=True, unique=True)
    expires_at = Column(DateTime, nullable=True)
    used_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=utc_now, nullable=False, index=True)

class Expense(Base):
    __tablename__ = "expenses"
    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    land_id = Column(Integer, ForeignKey("lands.id", ondelete="SET NULL"), nullable=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="SET NULL"), nullable=True)
    category = Column(String(100), nullable=False)
    description = Column(Text, default="")
    amount = Column(Float, nullable=False)
    expense_date = Column(Date, nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)
