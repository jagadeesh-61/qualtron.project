from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.security import get_current_user, require_roles

router = APIRouter(prefix="/api/ai-models", tags=["ai-models"])


@router.get("", response_model=list[schemas.AIModelRead])
def list_ai_models(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    return db.query(models.AIModel).order_by(models.AIModel.deployed_at.desc()).all()


@router.post("", response_model=schemas.AIModelRead, status_code=status.HTTP_201_CREATED)
def create_ai_model(
    payload: schemas.AIModelCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles("admin")),
):
    model = models.AIModel(**payload.model_dump())
    db.add(model)
    db.commit()
    db.refresh(model)
    return model
