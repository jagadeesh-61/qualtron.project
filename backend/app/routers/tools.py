from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.security import get_current_user, require_roles

router = APIRouter(prefix="/api/tools", tags=["tools"])


@router.get("", response_model=list[schemas.ToolRead])
def list_tools(
    due_soon: bool = False,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    q = db.query(models.Tool)
    if due_soon:
        q = q.filter(models.Tool.is_ok.is_(False))
    return q.order_by(models.Tool.calibration_due).all()


@router.post("", response_model=schemas.ToolRead, status_code=status.HTTP_201_CREATED)
def create_tool(
    payload: schemas.ToolCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles("admin", "inspector")),
):
    tool = models.Tool(**payload.model_dump())
    db.add(tool)
    db.commit()
    db.refresh(tool)
    return tool


@router.patch("/{tool_id}", response_model=schemas.ToolRead)
def update_tool(
    tool_id: int,
    payload: schemas.ToolCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles("admin", "inspector")),
):
    tool = db.get(models.Tool, tool_id)
    if not tool:
        raise HTTPException(status_code=404, detail="Tool not found")
    for field, value in payload.model_dump().items():
        setattr(tool, field, value)
    db.commit()
    db.refresh(tool)
    return tool
