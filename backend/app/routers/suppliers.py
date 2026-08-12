from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session, joinedload

from app import models, schemas
from app.database import get_db
from app.security import get_current_user, require_roles

router = APIRouter(prefix="/api/suppliers", tags=["suppliers"])


@router.get("", response_model=list[schemas.SupplierRead])
def list_suppliers(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    return db.query(models.Supplier).all()


@router.post("", response_model=schemas.SupplierRead, status_code=status.HTTP_201_CREATED)
def create_supplier(
    payload: schemas.SupplierCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles("admin", "manager")),
):
    supplier = models.Supplier(**payload.model_dump())
    db.add(supplier)
    db.commit()
    db.refresh(supplier)
    return supplier


@router.get("/quality")
def supplier_quality(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    """Latest delivery record per supplier — powers the supplier-quality table."""
    suppliers = db.query(models.Supplier).options(joinedload(models.Supplier.deliveries)).all()
    output = []
    for supplier in suppliers:
        if not supplier.deliveries:
            continue
        latest = sorted(supplier.deliveries, key=lambda d: d.period, reverse=True)[0]
        output.append(
            {
                "supplier": supplier.name,
                "deliveries": latest.deliveries,
                "ppm": latest.ppm,
                "quality": f"{latest.quality_pct}%",
            }
        )
    return output


@router.post("/deliveries", response_model=schemas.SupplierDeliveryRead, status_code=status.HTTP_201_CREATED)
def create_delivery(
    payload: schemas.SupplierDeliveryCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles("admin", "manager")),
):
    delivery = models.SupplierDelivery(**payload.model_dump())
    db.add(delivery)
    db.commit()
    db.refresh(delivery)
    return delivery
