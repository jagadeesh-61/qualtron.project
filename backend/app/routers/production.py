from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.security import get_current_user, require_roles

router = APIRouter(prefix="/api", tags=["production"])


# ------------------------------------------------------------- machines ---
@router.get("/machines", response_model=list[schemas.MachineRead])
def list_machines(
    line_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    q = db.query(models.Machine)
    if line_id:
        q = q.filter(models.Machine.line_id == line_id)
    return q.all()


@router.post("/machines", response_model=schemas.MachineRead, status_code=status.HTTP_201_CREATED)
def create_machine(
    payload: schemas.MachineCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles("admin")),
):
    machine = models.Machine(**payload.model_dump())
    db.add(machine)
    db.commit()
    db.refresh(machine)
    return machine


@router.patch("/machines/{machine_id}", response_model=schemas.MachineRead)
def update_machine(
    machine_id: int,
    payload: schemas.MachineCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles("admin", "manager")),
):
    machine = db.get(models.Machine, machine_id)
    if not machine:
        raise HTTPException(status_code=404, detail="Machine not found")
    for field, value in payload.model_dump().items():
        setattr(machine, field, value)
    db.commit()
    db.refresh(machine)
    return machine


# -------------------------------------------------------------- cameras ---
@router.get("/cameras", response_model=list[schemas.CameraRead])
def list_cameras(
    line_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    q = db.query(models.Camera)
    if line_id:
        q = q.filter(models.Camera.line_id == line_id)
    return q.all()


@router.post("/cameras", response_model=schemas.CameraRead, status_code=status.HTTP_201_CREATED)
def create_camera(
    payload: schemas.CameraCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles("admin")),
):
    camera = models.Camera(**payload.model_dump())
    db.add(camera)
    db.commit()
    db.refresh(camera)
    return camera


@router.patch("/cameras/{camera_id}", response_model=schemas.CameraRead)
def update_camera(
    camera_id: int,
    payload: schemas.CameraCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles("admin", "manager")),
):
    camera = db.get(models.Camera, camera_id)
    if not camera:
        raise HTTPException(status_code=404, detail="Camera not found")
    for field, value in payload.model_dump().items():
        setattr(camera, field, value)
    db.commit()
    db.refresh(camera)
    return camera


# -------------------------------------------------------------- products --
@router.get("/products", response_model=list[schemas.ProductRead])
def list_products(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    return db.query(models.Product).order_by(models.Product.name).all()


@router.post("/products", response_model=schemas.ProductRead, status_code=status.HTTP_201_CREATED)
def create_product(
    payload: schemas.ProductCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles("admin")),
):
    product = models.Product(**payload.model_dump())
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


@router.delete("/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(
    product_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles("admin")),
):
    product = db.get(models.Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    db.delete(product)
    db.commit()


# ---------------------------------------------------------------- batches -
@router.get("/batches", response_model=list[schemas.BatchRead])
def list_batches(
    product_id: int | None = None,
    plant_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    q = db.query(models.Batch)
    if product_id:
        q = q.filter(models.Batch.product_id == product_id)
    if plant_id:
        q = q.filter(models.Batch.plant_id == plant_id)
    return q.order_by(models.Batch.created_at.desc()).all()


@router.post("/batches", response_model=schemas.BatchRead, status_code=status.HTTP_201_CREATED)
def create_batch(
    payload: schemas.BatchCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles("admin", "manager", "operator")),
):
    batch = models.Batch(**payload.model_dump())
    db.add(batch)
    db.commit()
    db.refresh(batch)
    return batch
