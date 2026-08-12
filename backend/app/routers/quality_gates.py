from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.security import get_current_user, require_roles

router = APIRouter(prefix="/api/quality-gates", tags=["quality-gates"])


@router.get("", response_model=list[schemas.QualityGateRead])
def list_gates(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    return db.query(models.QualityGate).all()


@router.post("", response_model=schemas.QualityGateRead, status_code=status.HTTP_201_CREATED)
def create_gate(
    payload: schemas.QualityGateCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles("admin")),
):
    gate = models.QualityGate(**payload.model_dump())
    db.add(gate)
    db.commit()
    db.refresh(gate)
    return gate


@router.get("/performance")
def gate_performance(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    """Pass rate and fail count per gate — powers the gate-performance table."""
    gates = db.query(models.QualityGate).all()
    output = []
    for gate in gates:
        total = db.query(func.count(models.GateResult.id)).filter(models.GateResult.gate_id == gate.id).scalar()
        fails = (
            db.query(func.count(models.GateResult.id))
            .filter(
                models.GateResult.gate_id == gate.id,
                models.GateResult.status.in_([models.ResultEnum.REJECT, models.ResultEnum.FAIL]),
            )
            .scalar()
        )
        pass_rate = round((total - fails) / total * 100, 1) if total else 100.0
        output.append({"gate": gate.name, "passRate": f"{pass_rate}%", "fails": fails})
    return output


@router.post("/{gate_id}/results", response_model=schemas.GateResultRead, status_code=status.HTTP_201_CREATED)
def add_gate_result(
    gate_id: int,
    payload: schemas.GateResultCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles("admin", "inspector", "operator")),
):
    gate = db.get(models.QualityGate, gate_id)
    if not gate:
        raise HTTPException(status_code=404, detail="Quality gate not found")
    result = models.GateResult(gate_id=gate_id, **payload.model_dump(exclude={"gate_id"}))
    db.add(result)
    db.commit()
    db.refresh(result)
    return result


@router.get("/results", response_model=list[schemas.GateResultRead])
def list_gate_results(
    gate_id: int | None = None,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    q = db.query(models.GateResult)
    if gate_id:
        q = q.filter(models.GateResult.gate_id == gate_id)
    return q.order_by(models.GateResult.checked_at.desc()).limit(limit).all()
