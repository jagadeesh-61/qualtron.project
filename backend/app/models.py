import enum
from datetime import datetime

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class RoleEnum(str, enum.Enum):
    admin = "admin"
    manager = "manager"
    inspector = "inspector"
    operator = "operator"


class ResultEnum(str, enum.Enum):
    PASS = "PASS"
    REJECT = "REJECT"
    REVIEW = "REVIEW"
    FAIL = "FAIL"
    WARNING = "WARNING"


class SeverityEnum(str, enum.Enum):
    info = "info"
    warning = "warning"
    danger = "danger"


class PriorityEnum(str, enum.Enum):
    Low = "Low"
    Medium = "Medium"
    High = "High"


class CapaStatusEnum(str, enum.Enum):
    Open = "Open"
    InProgress = "In Progress"
    PendingVerification = "Pending Verification"
    Closed = "Closed"


class EquipmentStatusEnum(str, enum.Enum):
    Healthy = "Healthy"
    Warning = "Warning"
    Offline = "Offline"


# ---------------------------------------------------------------- plants ---
class Plant(Base):
    __tablename__ = "plants"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)

    lines: Mapped[list["Line"]] = relationship(back_populates="plant", cascade="all, delete-orphan")
    users: Mapped[list["User"]] = relationship(back_populates="plant")


class Line(Base):
    __tablename__ = "lines"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    plant_id: Mapped[int] = mapped_column(ForeignKey("plants.id"), nullable=False)

    plant: Mapped["Plant"] = relationship(back_populates="lines")
    machines: Mapped[list["Machine"]] = relationship(back_populates="line", cascade="all, delete-orphan")
    cameras: Mapped[list["Camera"]] = relationship(back_populates="line", cascade="all, delete-orphan")


class Shift(Base):
    __tablename__ = "shifts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    start_time: Mapped[str] = mapped_column(String(10), nullable=False)
    end_time: Mapped[str] = mapped_column(String(10), nullable=False)


# ------------------------------------------------------------- equipment ---
class Machine(Base):
    __tablename__ = "machines"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    line_id: Mapped[int] = mapped_column(ForeignKey("lines.id"), nullable=False)
    status: Mapped[EquipmentStatusEnum] = mapped_column(
        Enum(EquipmentStatusEnum), default=EquipmentStatusEnum.Healthy
    )
    tool_hours: Mapped[float] = mapped_column(Float, default=0)

    line: Mapped["Line"] = relationship(back_populates="machines")


class Camera(Base):
    __tablename__ = "cameras"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    line_id: Mapped[int] = mapped_column(ForeignKey("lines.id"), nullable=False)
    status: Mapped[EquipmentStatusEnum] = mapped_column(
        Enum(EquipmentStatusEnum), default=EquipmentStatusEnum.Healthy
    )
    inference_ms: Mapped[int] = mapped_column(Integer, default=120)
    fps: Mapped[int] = mapped_column(Integer, default=24)

    line: Mapped["Line"] = relationship(back_populates="cameras")


# --------------------------------------------------------------- product ---
class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    drawing_rev: Mapped[str | None] = mapped_column(String(20), nullable=True)

    batches: Mapped[list["Batch"]] = relationship(back_populates="product")


class Batch(Base):
    __tablename__ = "batches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), nullable=False)
    plant_id: Mapped[int] = mapped_column(ForeignKey("plants.id"), nullable=False)
    line_id: Mapped[int] = mapped_column(ForeignKey("lines.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    product: Mapped["Product"] = relationship(back_populates="batches")


# ------------------------------------------------------------------ users --
class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(160), unique=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[RoleEnum] = mapped_column(Enum(RoleEnum), nullable=False)
    title: Mapped[str | None] = mapped_column(String(120), nullable=True)
    initials: Mapped[str | None] = mapped_column(String(6), nullable=True)
    plant_id: Mapped[int | None] = mapped_column(ForeignKey("plants.id"), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    plant: Mapped["Plant | None"] = relationship(back_populates="users")


# ------------------------------------------------------------- inspection --
class Inspection(Base):
    __tablename__ = "inspections"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), nullable=False)
    batch_id: Mapped[int | None] = mapped_column(ForeignKey("batches.id"), nullable=True)
    line_id: Mapped[int] = mapped_column(ForeignKey("lines.id"), nullable=False)
    plant_id: Mapped[int] = mapped_column(ForeignKey("plants.id"), nullable=False)
    shift_id: Mapped[int | None] = mapped_column(ForeignKey("shifts.id"), nullable=True)
    operation: Mapped[str | None] = mapped_column(String(80), nullable=True)
    qty: Mapped[int] = mapped_column(Integer, default=1)
    priority: Mapped[PriorityEnum] = mapped_column(Enum(PriorityEnum), default=PriorityEnum.Medium)
    result: Mapped[ResultEnum] = mapped_column(Enum(ResultEnum), default=ResultEnum.REVIEW)
    ai_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    inspected_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    reviewed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    inspected_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    product: Mapped["Product"] = relationship()
    line: Mapped["Line"] = relationship()
    plant: Mapped["Plant"] = relationship()
    inspected_by: Mapped["User | None"] = relationship(foreign_keys=[inspected_by_id])
    reviewed_by: Mapped["User | None"] = relationship(foreign_keys=[reviewed_by_id])
    dimensions: Mapped[list["Dimension"]] = relationship(back_populates="inspection", cascade="all, delete-orphan")
    defects: Mapped[list["Defect"]] = relationship(back_populates="inspection", cascade="all, delete-orphan")


class Dimension(Base):
    __tablename__ = "dimensions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    inspection_id: Mapped[int] = mapped_column(ForeignKey("inspections.id"), nullable=False)
    n: Mapped[int] = mapped_column(Integer, nullable=False)
    characteristic: Mapped[str] = mapped_column(String(120), nullable=False)
    nominal: Mapped[str] = mapped_column(String(40), nullable=False)
    tolerance: Mapped[str] = mapped_column(String(40), nullable=False)
    measured: Mapped[str] = mapped_column(String(40), nullable=False)
    status: Mapped[ResultEnum] = mapped_column(Enum(ResultEnum), default=ResultEnum.PASS)

    inspection: Mapped["Inspection"] = relationship(back_populates="dimensions")


class Defect(Base):
    __tablename__ = "defects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    inspection_id: Mapped[int | None] = mapped_column(ForeignKey("inspections.id"), nullable=True)
    category: Mapped[str] = mapped_column(String(80), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    severity: Mapped[SeverityEnum] = mapped_column(Enum(SeverityEnum), default=SeverityEnum.warning)
    detected_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    inspection: Mapped["Inspection | None"] = relationship(back_populates="defects")


# --------------------------------------------------------------- quality ---
class QualityGate(Base):
    __tablename__ = "quality_gates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    plant_id: Mapped[int | None] = mapped_column(ForeignKey("plants.id"), nullable=True)
    line_id: Mapped[int | None] = mapped_column(ForeignKey("lines.id"), nullable=True)

    results: Mapped[list["GateResult"]] = relationship(back_populates="gate", cascade="all, delete-orphan")


class GateResult(Base):
    __tablename__ = "gate_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    gate_id: Mapped[int] = mapped_column(ForeignKey("quality_gates.id"), nullable=False)
    inspection_id: Mapped[int | None] = mapped_column(ForeignKey("inspections.id"), nullable=True)
    status: Mapped[ResultEnum] = mapped_column(Enum(ResultEnum), default=ResultEnum.PASS)
    method: Mapped[str | None] = mapped_column(String(60), nullable=True)
    checked_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    gate: Mapped["QualityGate"] = relationship(back_populates="results")


class CapaRecord(Base):
    __tablename__ = "capa_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    issue: Mapped[str] = mapped_column(String(255), nullable=False)
    owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    status: Mapped[CapaStatusEnum] = mapped_column(Enum(CapaStatusEnum), default=CapaStatusEnum.Open)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    owner: Mapped["User | None"] = relationship()


# ------------------------------------------------------------------ tools --
class Tool(Base):
    __tablename__ = "tools"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    calibration_due: Mapped[datetime] = mapped_column(Date, nullable=False)
    is_ok: Mapped[bool] = mapped_column(Boolean, default=True)


# -------------------------------------------------------------- supplier ---
class Supplier(Base):
    __tablename__ = "suppliers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(160), unique=True, nullable=False)

    deliveries: Mapped[list["SupplierDelivery"]] = relationship(
        back_populates="supplier", cascade="all, delete-orphan"
    )


class SupplierDelivery(Base):
    __tablename__ = "supplier_deliveries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    supplier_id: Mapped[int] = mapped_column(ForeignKey("suppliers.id"), nullable=False)
    deliveries: Mapped[int] = mapped_column(Integer, default=0)
    ppm: Mapped[int] = mapped_column(Integer, default=0)
    quality_pct: Mapped[float] = mapped_column(Float, default=100.0)
    period: Mapped[str] = mapped_column(String(20), nullable=False)

    supplier: Mapped["Supplier"] = relationship(back_populates="deliveries")


# ----------------------------------------------------------- ai / alerts ---
class AIModel(Base):
    __tablename__ = "ai_models"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    version: Mapped[str] = mapped_column(String(20), nullable=False)
    precision: Mapped[float] = mapped_column(Float, default=0)
    recall: Mapped[float] = mapped_column(Float, default=0)
    status: Mapped[str] = mapped_column(String(40), default="Deployed")
    deployed_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Alert(Base):
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    sub: Mapped[str | None] = mapped_column(String(255), nullable=True)
    severity: Mapped[SeverityEnum] = mapped_column(Enum(SeverityEnum), default=SeverityEnum.info)
    source: Mapped[str | None] = mapped_column(String(80), nullable=True)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    action: Mapped[str] = mapped_column(String(80), nullable=False)
    entity: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped["User | None"] = relationship()
