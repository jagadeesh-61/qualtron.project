from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app import models, schemas
from app.audit import log_action
from app.database import get_db
from app.security import get_current_user, require_roles

router = APIRouter(prefix="/api/inspections", tags=["inspections"])


def _with_names(insp: models.Inspection) -> schemas.InspectionRead:
    item = schemas.InspectionRead.model_validate(insp)
    item.product_name = insp.product.name if insp.product else None
    item.line_name = insp.line.name if insp.line else None
    item.plant_name = insp.plant.name if insp.plant else None
    return item


def _eager(q):
    return q.options(
        joinedload(models.Inspection.dimensions),
        joinedload(models.Inspection.defects),
        joinedload(models.Inspection.product),
        joinedload(models.Inspection.line),
        joinedload(models.Inspection.plant),
    )


@router.get("", response_model=list[schemas.InspectionRead])
def list_inspections(
    plant_id: int | None = None,
    line_id: int | None = None,
    result: models.ResultEnum | None = None,
    limit: int = 50,
    offset: int = 0,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    q = _eager(db.query(models.Inspection))
    if plant_id:
        q = q.filter(models.Inspection.plant_id == plant_id)
    if line_id:
        q = q.filter(models.Inspection.line_id == line_id)
    if result:
        q = q.filter(models.Inspection.result == result)
    rows = q.order_by(models.Inspection.inspected_at.desc()).offset(offset).limit(limit).all()
    return [_with_names(r) for r in rows]


@router.get("/queue", response_model=list[schemas.InspectionRead])
def inspection_queue(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    """Inspections awaiting a decision — the AI flagged them for human review."""
    rows = (
        _eager(db.query(models.Inspection))
        .filter(models.Inspection.result == models.ResultEnum.REVIEW)
        .order_by(models.Inspection.inspected_at.asc())
        .all()
    )
    return [_with_names(r) for r in rows]


@router.get("/{inspection_id}", response_model=schemas.InspectionRead)
def get_inspection(
    inspection_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    inspection = _eager(db.query(models.Inspection)).filter(models.Inspection.id == inspection_id).first()
    if not inspection:
        raise HTTPException(status_code=404, detail="Inspection not found")
    return _with_names(inspection)


@router.post("", response_model=schemas.InspectionRead, status_code=status.HTTP_201_CREATED)
def create_inspection(
    payload: schemas.InspectionCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles("admin", "inspector", "operator")),
):
    if db.query(models.Inspection).filter(models.Inspection.code == payload.code).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Inspection code already exists")

    data = payload.model_dump(exclude={"dimensions"})
    inspection = models.Inspection(**data, inspected_by_id=current_user.id)
    for dim in payload.dimensions:
        inspection.dimensions.append(models.Dimension(**dim.model_dump()))

    db.add(inspection)
    db.commit()
    db.refresh(inspection)
    log_action(db, current_user, "create", "inspection", inspection.id)
    return _with_names(inspection)


@router.patch("/{inspection_id}", response_model=schemas.InspectionRead)
def update_inspection(
    inspection_id: int,
    payload: schemas.InspectionUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles("admin", "inspector", "manager")),
):
    inspection = db.get(models.Inspection, inspection_id)
    if not inspection:
        raise HTTPException(status_code=404, detail="Inspection not found")

    data = payload.model_dump(exclude_unset=True)
    if "result" in data:
        inspection.reviewed_by_id = current_user.id
    for field, value in data.items():
        setattr(inspection, field, value)

    db.commit()
    db.refresh(inspection)
    log_action(db, current_user, "update", "inspection", inspection.id, details=f"result={inspection.result.value}")
    return _with_names(inspection)


@router.post("/{inspection_id}/dimensions", response_model=schemas.DimensionRead, status_code=status.HTTP_201_CREATED)
def add_dimension(
    inspection_id: int,
    payload: schemas.DimensionCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles("admin", "inspector")),
):
    inspection = db.get(models.Inspection, inspection_id)
    if not inspection:
        raise HTTPException(status_code=404, detail="Inspection not found")
    dimension = models.Dimension(inspection_id=inspection_id, **payload.model_dump())
    db.add(dimension)
    db.commit()
    db.refresh(dimension)
    return dimension
