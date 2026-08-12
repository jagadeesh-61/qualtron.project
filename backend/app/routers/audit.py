from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.security import require_roles

router = APIRouter(prefix="/api/audit-logs", tags=["audit"])


@router.get("", response_model=list[schemas.AuditLogRead])
def list_audit_logs(
    user_id: int | None = None,
    entity: str | None = None,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles("admin")),
):
    q = db.query(models.AuditLog)
    if user_id:
        q = q.filter(models.AuditLog.user_id == user_id)
    if entity:
        q = q.filter(models.AuditLog.entity == entity)
    return q.order_by(models.AuditLog.created_at.desc()).limit(limit).all()
