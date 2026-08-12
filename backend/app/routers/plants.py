from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.security import get_current_user, require_roles

router = APIRouter(prefix="/api/plants", tags=["plants"])


@router.get("", response_model=list[schemas.PlantRead])
def list_plants(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    return db.query(models.Plant).order_by(models.Plant.name).all()


@router.post("", response_model=schemas.PlantRead, status_code=status.HTTP_201_CREATED)
def create_plant(
    payload: schemas.PlantCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles("admin")),
):
    plant = models.Plant(**payload.model_dump())
    db.add(plant)
    db.commit()
    db.refresh(plant)
    return plant


@router.delete("/{plant_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_plant(
    plant_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles("admin")),
):
    plant = db.get(models.Plant, plant_id)
    if not plant:
        raise HTTPException(status_code=404, detail="Plant not found")
    db.delete(plant)
    db.commit()


@router.get("/lines", response_model=list[schemas.LineRead])
def list_lines(
    plant_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    q = db.query(models.Line)
    if plant_id:
        q = q.filter(models.Line.plant_id == plant_id)
    return q.order_by(models.Line.name).all()


@router.post("/lines", response_model=schemas.LineRead, status_code=status.HTTP_201_CREATED)
def create_line(
    payload: schemas.LineCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles("admin")),
):
    line = models.Line(**payload.model_dump())
    db.add(line)
    db.commit()
    db.refresh(line)
    return line


@router.delete("/lines/{line_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_line(
    line_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles("admin")),
):
    line = db.get(models.Line, line_id)
    if not line:
        raise HTTPException(status_code=404, detail="Line not found")
    db.delete(line)
    db.commit()


@router.get("/shifts", response_model=list[schemas.ShiftRead])
def list_shifts(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    return db.query(models.Shift).all()


@router.post("/shifts", response_model=schemas.ShiftRead, status_code=status.HTTP_201_CREATED)
def create_shift(
    payload: schemas.ShiftCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles("admin")),
):
    shift = models.Shift(**payload.model_dump())
    db.add(shift)
    db.commit()
    db.refresh(shift)
    return shift
