from datetime import datetime, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import Integer, cast, func
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.security import get_current_user

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/inspection-trend")
def inspection_trend(
    days: int = 7,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """Daily inspection volume, defect count and pass rate for the last N days."""
    since = datetime.utcnow() - timedelta(days=days)
    day_col = func.date(models.Inspection.inspected_at)

    rows = (
        db.query(
            day_col.label("day"),
            func.count(models.Inspection.id).label("inspections"),
            func.sum(
                cast(models.Inspection.result == models.ResultEnum.PASS, Integer)
            ).label("passes"),
        )
        .filter(models.Inspection.inspected_at >= since)
        .group_by(day_col)
        .order_by(day_col)
        .all()
    )

    defect_rows = dict(
        db.query(func.date(models.Defect.detected_at), func.count(models.Defect.id))
        .filter(models.Defect.detected_at >= since)
        .group_by(func.date(models.Defect.detected_at))
        .all()
    )

    output = []
    for day, inspections, passes in rows:
        passes = passes or 0
        pass_rate = round(passes / inspections * 100, 1) if inspections else 0
        output.append(
            {
                "day": str(day),
                "inspections": inspections,
                "defects": defect_rows.get(day, 0),
                "quality": pass_rate,
                "passRate": pass_rate,
            }
        )
    return output


@router.get("/plant-performance")
def plant_performance(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    plants = db.query(models.Plant).all()
    output = []
    for plant in plants:
        total = (
            db.query(func.count(models.Inspection.id))
            .filter(models.Inspection.plant_id == plant.id)
            .scalar()
        )
        passes = (
            db.query(func.count(models.Inspection.id))
            .filter(
                models.Inspection.plant_id == plant.id,
                models.Inspection.result == models.ResultEnum.PASS,
            )
            .scalar()
        )
        pass_rate = round(passes / total * 100, 1) if total else 0
        output.append(
            {
                "plant": plant.name,
                "inspections": total,
                "passRate": f"{pass_rate}%",
                "quality": f"{pass_rate}%",
                "trend": "up" if pass_rate >= 95 else "down",
            }
        )
    return output


@router.get("/user-activity")
def user_activity(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    rows = db.query(models.User.role, func.count(models.User.id)).group_by(models.User.role).all()
    return [{"role": role.value, "users": count} for role, count in rows]


@router.get("/recent-logins")
def recent_logins(
    limit: int = 10,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    cutoff = datetime.utcnow() - timedelta(minutes=15)
    users = (
        db.query(models.User)
        .filter(models.User.last_login_at.isnot(None))
        .order_by(models.User.last_login_at.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "user": u.name,
            "role": u.role.value,
            "plant": u.plant.name if u.plant else None,
            "time": u.last_login_at.isoformat() if u.last_login_at else None,
            "online": bool(u.last_login_at and u.last_login_at >= cutoff),
        }
        for u in users
    ]


@router.get("/week-summary")
def week_summary(
    days: int = 7,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """Aggregate totals over the trailing N days — powers the top KPI row on every dashboard."""
    since = datetime.utcnow() - timedelta(days=days)
    base = db.query(models.Inspection).filter(models.Inspection.inspected_at >= since)

    total = base.count()
    passed = base.filter(models.Inspection.result == models.ResultEnum.PASS).count()
    rejected = base.filter(
        models.Inspection.result.in_([models.ResultEnum.REJECT, models.ResultEnum.FAIL])
    ).count()
    review = base.filter(
        models.Inspection.result.in_([models.ResultEnum.REVIEW, models.ResultEnum.WARNING])
    ).count()
    qty_total = (
        db.query(func.sum(models.Inspection.qty))
        .filter(models.Inspection.inspected_at >= since)
        .scalar()
        or 0
    )

    return {
        "totalInspections": total,
        "passed": passed,
        "rejected": rejected,
        "inReview": review,
        "qualityScore": round(passed / total * 100, 1) if total else 0,
        "passRate": round(passed / total * 100, 1) if total else 0,
        "productionOutput": qty_total,
    }


@router.get("/summary")
def dashboard_summary(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    today = datetime.utcnow().date()
    total_today = (
        db.query(func.count(models.Inspection.id))
        .filter(func.date(models.Inspection.inspected_at) == today)
        .scalar()
    )
    passes_today = (
        db.query(func.count(models.Inspection.id))
        .filter(
            func.date(models.Inspection.inspected_at) == today,
            models.Inspection.result == models.ResultEnum.PASS,
        )
        .scalar()
    )
    return {
        "inspectionsToday": total_today,
        "passRateToday": round(passes_today / total_today * 100, 1) if total_today else 0,
        "openCapa": db.query(func.count(models.CapaRecord.id))
        .filter(models.CapaRecord.status != models.CapaStatusEnum.Closed)
        .scalar(),
        "unreadAlerts": db.query(func.count(models.Alert.id))
        .filter(models.Alert.is_read.is_(False))
        .scalar(),
        "pendingReview": db.query(func.count(models.Inspection.id))
        .filter(models.Inspection.result == models.ResultEnum.REVIEW)
        .scalar(),
    }
