from sqlalchemy import func
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.security import get_current_user, require_roles

router = APIRouter(prefix="/api/defects", tags=["defects"])


@router.get("", response_model=list[schemas.DefectRead])
def list_defects(
    category: str | None = None,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    q = db.query(models.Defect)
    if category:
        q = q.filter(models.Defect.category == category)
    return q.order_by(models.Defect.detected_at.desc()).limit(limit).all()


@router.get("/distribution")
def defect_distribution(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    """Category breakdown with percentage share — powers the defect pie/pareto charts."""
    rows = (
        db.query(models.Defect.category, func.count(models.Defect.id))
        .group_by(models.Defect.category)
        .all()
    )
    total = sum(count for _, count in rows) or 1
    return [
        {"name": category, "count": count, "value": round(count / total * 100, 1)}
        for category, count in sorted(rows, key=lambda r: r[1], reverse=True)
    ]


@router.post("", response_model=schemas.DefectRead, status_code=status.HTTP_201_CREATED)
def create_defect(
    payload: schemas.DefectCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles("admin", "inspector", "operator")),
):
    defect = models.Defect(**payload.model_dump())
    db.add(defect)
    db.commit()
    db.refresh(defect)
    return defect
