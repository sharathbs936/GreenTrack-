from datetime import date
from pydantic import AliasChoices, BaseModel, ConfigDict, EmailStr, Field, model_validator

class RegisterInput(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    username: str = Field(min_length=3, max_length=60, pattern=r"^[a-zA-Z0-9_.-]+$")
    email: EmailStr
    phone: str = Field(min_length=7, max_length=30)
    village: str = Field(min_length=1, max_length=100)
    district: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=10, max_length=128)

class LoginInput(BaseModel):
    identifier: str = Field(min_length=1, max_length=255, validation_alias=AliasChoices("identifier", "email", "username"))
    password: str

class LandInput(BaseModel):
    landowner_name: str = Field(min_length=2, max_length=120)
    village: str = Field(min_length=1, max_length=100)
    district: str = Field(min_length=1, max_length=100)
    area_hectares: float = Field(gt=0, le=100000)
    soil_type: str
    water_availability: str
    condition: str
    description: str = ""
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)

class PlanInput(BaseModel):
    land_id: int
    preferred_type: str = "Native mixed forest"

class PlanPreviewInput(BaseModel):
    area_hectares: float = Field(gt=0, le=100000)
    soil_type: str = Field(min_length=1, max_length=80)
    water_availability: str = Field(min_length=1, max_length=60)
    preferred_type: str = "Native mixed forest"

class SurvivalInput(BaseModel):
    land_id: int
    plan_id: int | None = None
    total_planted: int = Field(gt=0)
    living: int = Field(ge=0)
    unhealthy: int = Field(ge=0)
    dead: int = Field(ge=0)
    replacements: int = Field(default=0, ge=0)
    monitored_on: date
    remarks: str = ""
    @model_validator(mode="after")
    def counts_valid(self):
        if self.living + self.unhealthy + self.dead != self.total_planted:
            raise ValueError("Living, unhealthy and dead counts must equal total planted")
        return self

class ExpenseInput(BaseModel):
    land_id: int | None = None
    project_id: int | None = None
    category: str = Field(min_length=2, max_length=100)
    description: str = ""
    amount: float = Field(gt=0, le=100000000)
    expense_date: date

class TaskInput(BaseModel):
    land_id: int
    task_name: str = Field(min_length=2, max_length=120)
    description: str = ""
    due_date: date

class VolunteerInput(BaseModel):
    full_name: str
    email: EmailStr
    phone: str
    village: str
    district: str
    interest: str
    availability: str

class ObservationInput(BaseModel):
    plant_name: str
    land_id: int | None = None
    project_id: int | None = None
    observed_on: date
    image_path: str | None = None
    notes: str = ""
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    gps_accuracy: float | None = Field(default=None, ge=0)
    village: str = ""
    district: str = ""

class ProjectInput(BaseModel):
    title: str
    description: str
    location: str
    starts_on: date
    ends_on: date | None = None

class EventInput(BaseModel):
    title: str
    description: str = ""
    location: str
    event_date: date
    project_id: int | None = None

class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)
