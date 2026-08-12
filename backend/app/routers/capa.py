from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app import models, schemas
from app.audit import log_action
from app.database import get_db
from app.security import get_current_user, require_roles

router = APIRouter(prefix="/api/capa", tags=["capa"])


def _with_owner(record: models.CapaRecord) -> schemas.CapaRead:
    item = schemas.CapaRead.model_validate(record)
    item.owner_name = record.owner.name if record.owner else None
    return item


@router.get("", response_model=list[schemas.CapaRead])
def list_capa(
    status_filter: models.CapaStatusEnum | None = None,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    q = db.query(models.CapaRecord).options(joinedload(models.CapaRecord.owner))
    if status_filter:
        q = q.filter(models.CapaRecord.status == status_filter)
    rows = q.order_by(models.CapaRecord.created_at.desc()).all()
    return [_with_owner(r) for r in rows]


@router.get("/counters")
def capa_counters(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    rows = (
        db.query(models.CapaRecord.status, func.count(models.CapaRecord.id))
        .group_by(models.CapaRecord.status)
        .all()
    )
    counts = {status_.value: count for status_, count in rows}
    return {
        "open": counts.get("Open", 0),
        "inProgress": counts.get("In Progress", 0),
        "pendingVerification": counts.get("Pending Verification", 0),
        "closed": counts.get("Closed", 0),
    }


@router.post("", response_model=schemas.CapaRead, status_code=status.HTTP_201_CREATED)
def create_capa(
    payload: schemas.CapaCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles("admin", "manager", "inspector")),
):
    if db.query(models.CapaRecord).filter(models.CapaRecord.code == payload.code).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="CAPA code already exists")
    record = models.CapaRecord(**payload.model_dump())
    db.add(record)
    db.commit()
    db.refresh(record)
    log_action(db, current_user, "create", "capa", record.id)
    return _with_owner(record)


@router.patch("/{capa_id}", response_model=schemas.CapaRead)
def update_capa(
    capa_id: int,
    payload: schemas.CapaUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles("admin", "manager", "inspector")),
):
    record = db.get(models.CapaRecord, capa_id)
    if not record:
        raise HTTPException(status_code=404, detail="CAPA record not found")

    data = payload.model_dump(exclude_unset=True)
    for field, value in data.items():
        setattr(record, field, value)
    if data.get("status") == models.CapaStatusEnum.Closed:
        record.closed_at = datetime.utcnow()

    db.commit()
    db.refresh(record)
    log_action(db, current_user, "update", "capa", record.id, details=f"status={record.status.value}")
    return _with_owner(record)
