from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, EmailStr

from app.models import (
    CapaStatusEnum,
    EquipmentStatusEnum,
    PriorityEnum,
    ResultEnum,
    RoleEnum,
    SeverityEnum,
)


# ------------------------------------------------------------------ auth ---
class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: "UserRead"


# ------------------------------------------------------------------ user ---
class UserBase(BaseModel):
    name: str
    email: EmailStr
    role: RoleEnum
    title: str | None = None
    initials: str | None = None
    plant_id: int | None = None


class UserCreate(UserBase):
    password: str


class UserUpdate(BaseModel):
    name: str | None = None
    title: str | None = None
    role: RoleEnum | None = None
    plant_id: int | None = None
    is_active: bool | None = None
    password: str | None = None


class UserRead(UserBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    is_active: bool
    created_at: datetime
    last_login_at: datetime | None = None


# ----------------------------------------------------------------- plant ---
class PlantBase(BaseModel):
    name: str
    code: str


class PlantCreate(PlantBase):
    pass


class PlantRead(PlantBase):
    model_config = ConfigDict(from_attributes=True)
    id: int


class LineBase(BaseModel):
    name: str
    plant_id: int


class LineCreate(LineBase):
    pass


class LineRead(LineBase):
    model_config = ConfigDict(from_attributes=True)
    id: int


class ShiftBase(BaseModel):
    name: str
    start_time: str
    end_time: str


class ShiftCreate(ShiftBase):
    pass


class ShiftRead(ShiftBase):
    model_config = ConfigDict(from_attributes=True)
    id: int


# ------------------------------------------------------------- equipment --
class MachineBase(BaseModel):
    code: str
    name: str
    line_id: int
    status: EquipmentStatusEnum = EquipmentStatusEnum.Healthy
    tool_hours: float = 0


class MachineCreate(MachineBase):
    pass


class MachineRead(MachineBase):
    model_config = ConfigDict(from_attributes=True)
    id: int


class CameraBase(BaseModel):
    code: str
    line_id: int
    status: EquipmentStatusEnum = EquipmentStatusEnum.Healthy
    inference_ms: int = 120
    fps: int = 24


class CameraCreate(CameraBase):
    pass


class CameraRead(CameraBase):
    model_config = ConfigDict(from_attributes=True)
    id: int


# --------------------------------------------------------------- product --
class ProductBase(BaseModel):
    code: str
    name: str
    drawing_rev: str | None = None


class ProductCreate(ProductBase):
    pass


class ProductRead(ProductBase):
    model_config = ConfigDict(from_attributes=True)
    id: int


class BatchBase(BaseModel):
    code: str
    product_id: int
    plant_id: int
    line_id: int


class BatchCreate(BatchBase):
    pass


class BatchRead(BatchBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime


# ----------------------------------------------------------- inspection ---
class DimensionBase(BaseModel):
    n: int
    characteristic: str
    nominal: str
    tolerance: str
    measured: str
    status: ResultEnum = ResultEnum.PASS


class DimensionCreate(DimensionBase):
    pass


class DimensionRead(DimensionBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    inspection_id: int


class DefectBase(BaseModel):
    category: str
    description: str | None = None
    severity: SeverityEnum = SeverityEnum.warning
    inspection_id: int | None = None


class DefectCreate(DefectBase):
    pass


class DefectRead(DefectBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    detected_at: datetime


class InspectionBase(BaseModel):
    code: str
    product_id: int
    batch_id: int | None = None
    line_id: int
    plant_id: int
    shift_id: int | None = None
    operation: str | None = None
    qty: int = 1
    priority: PriorityEnum = PriorityEnum.Medium
    result: ResultEnum = ResultEnum.REVIEW
    ai_confidence: float | None = None
    notes: str | None = None


class InspectionCreate(InspectionBase):
    dimensions: list[DimensionCreate] = []


class InspectionUpdate(BaseModel):
    result: ResultEnum | None = None
    notes: str | None = None
    reviewed_by_id: int | None = None


class InspectionRead(InspectionBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    inspected_by_id: int | None = None
    reviewed_by_id: int | None = None
    inspected_at: datetime
    dimensions: list[DimensionRead] = []
    defects: list[DefectRead] = []
    product_name: str | None = None
    line_name: str | None = None
    plant_name: str | None = None


# --------------------------------------------------------------- quality --
class QualityGateBase(BaseModel):
    name: str
    plant_id: int | None = None
    line_id: int | None = None


class QualityGateCreate(QualityGateBase):
    pass


class QualityGateRead(QualityGateBase):
    model_config = ConfigDict(from_attributes=True)
    id: int


class GateResultBase(BaseModel):
    gate_id: int
    inspection_id: int | None = None
    status: ResultEnum = ResultEnum.PASS
    method: str | None = None


class GateResultCreate(GateResultBase):
    pass


class GateResultRead(GateResultBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    checked_at: datetime


class CapaBase(BaseModel):
    code: str
    issue: str
    owner_id: int | None = None
    status: CapaStatusEnum = CapaStatusEnum.Open


class CapaCreate(CapaBase):
    pass


class CapaUpdate(BaseModel):
    issue: str | None = None
    owner_id: int | None = None
    status: CapaStatusEnum | None = None


class CapaRead(CapaBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime
    closed_at: datetime | None = None
    owner_name: str | None = None


# ------------------------------------------------------------------ tool ---
class ToolBase(BaseModel):
    code: str
    name: str
    calibration_due: date
    is_ok: bool = True


class ToolCreate(ToolBase):
    pass


class ToolRead(ToolBase):
    model_config = ConfigDict(from_attributes=True)
    id: int


# -------------------------------------------------------------- supplier --
class SupplierBase(BaseModel):
    name: str


class SupplierCreate(SupplierBase):
    pass


class SupplierRead(SupplierBase):
    model_config = ConfigDict(from_attributes=True)
    id: int


class SupplierDeliveryBase(BaseModel):
    supplier_id: int
    deliveries: int
    ppm: int
    quality_pct: float
    period: str


class SupplierDeliveryCreate(SupplierDeliveryBase):
    pass


class SupplierDeliveryRead(SupplierDeliveryBase):
    model_config = ConfigDict(from_attributes=True)
    id: int


# ----------------------------------------------------------- ai / alerts --
class AIModelBase(BaseModel):
    name: str
    version: str
    precision: float
    recall: float
    status: str = "Deployed"


class AIModelCreate(AIModelBase):
    pass


class AIModelRead(AIModelBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    deployed_at: datetime


class AlertBase(BaseModel):
    title: str
    sub: str | None = None
    severity: SeverityEnum = SeverityEnum.info
    source: str | None = None


class AlertCreate(AlertBase):
    pass


class AlertRead(AlertBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    is_read: bool
    created_at: datetime


class AuditLogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int | None = None
    action: str
    entity: str
    entity_id: int | None = None
    details: str | None = None
    created_at: datetime
