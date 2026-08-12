"""Seed the database with demo data shaped like the Qualtrion frontend mocks
(see frontend/pixel-perfect-magic-785/src/lib/qualtrion-data.ts).

Run with:  python -m app.seed
"""

import random
from datetime import datetime, timedelta

from app import models
from app.database import Base, SessionLocal, engine
from app.security import hash_password

random.seed(42)

PLANT_NAMES = ["Plant - 01", "Plant - 02", "Plant - 03", "Plant - 04"]
LINE_NAMES = ["Line 1 - Machining", "Line 2 - Turning", "Line 3 - Assembly", "Line 4 - Packing"]
SHIFTS = [
    ("Morning Shift", "06:00", "14:00"),
    ("Evening Shift", "14:00", "22:00"),
    ("Night Shift", "22:00", "06:00"),
]
PRODUCTS = [
    ("PRD-FLH", "Flange Housing"),
    ("PRD-GRS", "Gear Shaft"),
    ("PRD-VLB", "Valve Body"),
    ("PRD-CNT", "Connector"),
    ("PRD-BRC", "Bearing Cap"),
    ("PRD-CVP", "Cover Plate"),
]
DEFECT_CATEGORIES = [
    ("Surface Defects", 120),
    ("Dimension Errors", 80),
    ("Misalignment", 51),
    ("Cracks", 36),
    ("Others", 25),
]
RESULTS = [models.ResultEnum.PASS] * 7 + [
    models.ResultEnum.REJECT,
    models.ResultEnum.REVIEW,
    models.ResultEnum.WARNING,
]


def seed() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    if db.query(models.Plant).first():
        print("Database already seeded — skipping.")
        db.close()
        return

    # ---- plants, lines, shifts ------------------------------------------
    plants = [models.Plant(name=name, code=f"P{i+1:02d}") for i, name in enumerate(PLANT_NAMES)]
    db.add_all(plants)
    db.flush()

    lines_by_plant: dict[int, list[models.Line]] = {}
    for plant in plants:
        plant_lines = [models.Line(name=name, plant_id=plant.id) for name in LINE_NAMES]
        db.add_all(plant_lines)
        db.flush()
        lines_by_plant[plant.id] = plant_lines

    shifts = [models.Shift(name=n, start_time=s, end_time=e) for n, s, e in SHIFTS]
    db.add_all(shifts)
    db.flush()

    # ---- users ------------------------------------------------------------
    users_data = [
        ("System Admin", "admin@qualtrion.io", models.RoleEnum.admin, "Plant Systems Administrator", "SA", plants[0].id),
        ("Ramesh Kumar", "ramesh.kumar@qualtrion.io", models.RoleEnum.manager, "Quality Manager", "RK", plants[0].id),
        ("Sujatha", "sujatha@qualtrion.io", models.RoleEnum.inspector, "Quality Inspector", "S", plants[2].id),
        ("Mahesh Babu", "mahesh.babu@qualtrion.io", models.RoleEnum.operator, "Production Operator", "MB", plants[1].id),
        ("Arun Kumar", "arun.kumar@qualtrion.io", models.RoleEnum.manager, "Manager", "AK", plants[0].id),
        ("Priya Sharma", "priya.sharma@qualtrion.io", models.RoleEnum.inspector, "Quality Inspector", "PS", plants[3].id),
    ]
    users = []
    for name, email, role, title, initials, plant_id in users_data:
        user = models.User(
            name=name,
            email=email,
            hashed_password=hash_password("qualtrion-demo"),
            role=role,
            title=title,
            initials=initials,
            plant_id=plant_id,
            last_login_at=datetime.utcnow() - timedelta(minutes=random.randint(0, 600)),
        )
        users.append(user)
    db.add_all(users)
    db.flush()
    admin, manager, inspector, operator, arun, priya = users

    # ---- machines & cameras -------------------------------------------------
    machines = []
    for plant_lines in lines_by_plant.values():
        for i, line in enumerate(plant_lines):
            machines.append(
                models.Machine(
                    code=f"CNC-{line.id:03d}-{i+1}",
                    name=f"{LINE_NAMES[i].split(' - ')[1]} Machine {i+1}",
                    line_id=line.id,
                    status=models.EquipmentStatusEnum.Healthy,
                    tool_hours=random.uniform(50, 450),
                )
            )
    db.add_all(machines)

    all_lines = [l for lines in lines_by_plant.values() for l in lines]
    cameras = []
    for i in range(8):
        status = (
            models.EquipmentStatusEnum.Offline
            if i == 6
            else models.EquipmentStatusEnum.Warning
            if i == 3
            else models.EquipmentStatusEnum.Healthy
        )
        cameras.append(
            models.Camera(
                code=f"CAM-0{i+1}",
                line_id=all_lines[i % len(all_lines)].id,
                status=status,
                inference_ms=120 + i * 9,
                fps=24 + (i % 5),
            )
        )
    db.add_all(cameras)
    db.flush()

    # ---- products & batches -----------------------------------------------
    products = [models.Product(code=code, name=name, drawing_rev="Rev.03") for code, name in PRODUCTS]
    db.add_all(products)
    db.flush()

    batch = models.Batch(
        code="BATCH-250520-03",
        product_id=products[0].id,
        plant_id=plants[0].id,
        line_id=lines_by_plant[plants[0].id][2].id,
    )
    db.add(batch)
    db.flush()

    # ---- quality gates ------------------------------------------------------
    gate_names = [
        "Incoming Inspection",
        "In-Process Check 1",
        "In-Process Check 2",
        "Final Inspection",
        "Packing Inspection",
    ]
    gates = [models.QualityGate(name=n, plant_id=plants[0].id) for n in gate_names]
    db.add_all(gates)
    db.flush()

    # ---- tools / gauges -------------------------------------------------
    today = datetime.utcnow().date()
    tools = [
        models.Tool(code="TL-VC-01", name="Vernier Caliper", calibration_due=today + timedelta(days=13), is_ok=True),
        models.Tool(code="TL-MC-02", name="Micrometer", calibration_due=today + timedelta(days=13), is_ok=True),
        models.Tool(code="TL-HG-03", name="Height Gauge", calibration_due=today + timedelta(days=14), is_ok=True),
        models.Tool(code="TL-TPG-04", name="Thread Plug Gauge", calibration_due=today + timedelta(days=15), is_ok=False),
    ]
    db.add_all(tools)

    # ---- suppliers ----------------------------------------------------------
    supplier_data = [
        ("Suppliers Pvt. Ltd.", 48, 320, 96.2),
        ("Precision Components", 36, 450, 94.1),
        ("Global Parts Inc.", 52, 280, 97.1),
        ("Nexa Industries", 41, 510, 93.3),
        ("Techno Castings", 39, 620, 91.8),
    ]
    for name, deliveries, ppm, quality in supplier_data:
        supplier = models.Supplier(name=name)
        db.add(supplier)
        db.flush()
        db.add(
            models.SupplierDelivery(
                supplier_id=supplier.id,
                deliveries=deliveries,
                ppm=ppm,
                quality_pct=quality,
                period=today.isoformat()[:7],
            )
        )

    # ---- capa -----------------------------------------------------------
    capa_data = [
        ("CAPA-1258", "Surface scratches on flange", inspector.id, models.CapaStatusEnum.InProgress),
        ("CAPA-1257", "Dimension variation - Valve body", operator.id, models.CapaStatusEnum.Open),
        ("CAPA-1256", "Thread damage in connector", arun.id, models.CapaStatusEnum.PendingVerification),
        ("CAPA-1255", "Misalignment in bearing cap", priya.id, models.CapaStatusEnum.Closed),
    ]
    for code, issue, owner_id, capa_status in capa_data:
        db.add(
            models.CapaRecord(
                code=code,
                issue=issue,
                owner_id=owner_id,
                status=capa_status,
                closed_at=datetime.utcnow() if capa_status == models.CapaStatusEnum.Closed else None,
            )
        )

    # ---- ai models ------------------------------------------------------
    db.add_all(
        [
            models.AIModel(name="QTN-Vision", version="v3.2", precision=93.6, recall=92.1, status="Deployed"),
            models.AIModel(name="QTN-Vision", version="v3.1", precision=95.4, recall=94.6, status="Retired"),
        ]
    )

    # ---- alerts -----------------------------------------------------------
    alerts_data = [
        ("Camera Disconnected", "Assembly Line 3 - Camera 07", models.SeverityEnum.danger, "camera"),
        ("High Defect Rate", "CNC Machine #12 - Surface Defects", models.SeverityEnum.warning, "quality"),
        ("Storage Space Low", "Server storage 73% used", models.SeverityEnum.warning, "system"),
        ("Backup Completed", "Daily backup completed successfully", models.SeverityEnum.info, "system"),
        ("Dimension Out Of Tolerance", "Part ID: P-7845 (Valve Body)", models.SeverityEnum.warning, "quality"),
        ("Machine Vibration Alert", "CNC Machine #12", models.SeverityEnum.warning, "machine"),
        ("Quality Gate Failed", "Final Inspection Gate", models.SeverityEnum.danger, "quality"),
        ("Tool Wear Alert - Drill Bit", "CNC-DRL-07", models.SeverityEnum.danger, "machine"),
        ("Model Drift Warning", "Model v3.2 precision -2.8%", models.SeverityEnum.warning, "ai"),
    ]
    for i, (title, sub, severity, source) in enumerate(alerts_data):
        db.add(
            models.Alert(
                title=title,
                sub=sub,
                severity=severity,
                source=source,
                created_at=datetime.utcnow() - timedelta(minutes=i * 7),
                is_read=False,
            )
        )

    db.commit()

    # ---- inspections + dimensions + defects + gate results -----------------
    inspection_seq = 874500
    for day_offset in range(7, -1, -1):
        day = datetime.utcnow() - timedelta(days=day_offset)
        for plant in plants:
            plant_lines = lines_by_plant[plant.id]
            for _ in range(random.randint(8, 16)):
                inspection_seq += 1
                line = random.choice(plant_lines)
                product = random.choice(products)
                result = random.choice(RESULTS)
                inspected_by = random.choice([inspector, operator])

                inspection = models.Inspection(
                    code=f"INS-{inspection_seq}",
                    product_id=product.id,
                    batch_id=batch.id if product.id == products[0].id else None,
                    line_id=line.id,
                    plant_id=plant.id,
                    shift_id=random.choice(shifts).id,
                    operation=random.choice(["Drilling", "Turning", "Milling", "Grinding", "Assembly"]),
                    qty=random.randint(5, 25),
                    priority=random.choice(list(models.PriorityEnum)),
                    result=result,
                    ai_confidence=round(random.uniform(0.72, 0.99), 2),
                    inspected_by_id=inspected_by.id,
                    inspected_at=day.replace(
                        hour=random.randint(6, 21), minute=random.randint(0, 59)
                    ),
                )
                db.add(inspection)
                db.flush()

                if result in (models.ResultEnum.REJECT, models.ResultEnum.FAIL):
                    category = random.choices(
                        [c for c, _ in DEFECT_CATEGORIES],
                        weights=[w for _, w in DEFECT_CATEGORIES],
                    )[0]
                    db.add(
                        models.Defect(
                            inspection_id=inspection.id,
                            category=category,
                            description=f"{category} detected on {product.name}",
                            severity=models.SeverityEnum.danger
                            if result == models.ResultEnum.FAIL
                            else models.SeverityEnum.warning,
                            detected_at=inspection.inspected_at,
                        )
                    )

                gate = random.choice(gates)
                db.add(
                    models.GateResult(
                        gate_id=gate.id,
                        inspection_id=inspection.id,
                        status=result,
                        method=random.choice(["Visual", "Dimensional", "Presence"]),
                        checked_at=inspection.inspected_at,
                    )
                )

    # a couple of extra standalone defects so /defects/distribution has full spread
    for category, count in DEFECT_CATEGORIES:
        for _ in range(max(count // 20, 1)):
            db.add(
                models.Defect(
                    category=category,
                    description=f"{category} sample entry",
                    severity=random.choice(list(models.SeverityEnum)),
                    detected_at=datetime.utcnow() - timedelta(hours=random.randint(0, 168)),
                )
            )

    # dimensional checks for one known inspection (mirrors the frontend mock table)
    sample_inspection = (
        db.query(models.Inspection).filter(models.Inspection.product_id == products[2].id).first()
    )
    if sample_inspection:
        db.add_all(
            [
                models.Dimension(
                    inspection_id=sample_inspection.id, n=1, characteristic="Outer Diameter",
                    nominal="50.00", tolerance="±0.10", measured="50.03", status=models.ResultEnum.PASS,
                ),
                models.Dimension(
                    inspection_id=sample_inspection.id, n=2, characteristic="Inner Diameter",
                    nominal="20.00", tolerance="±0.05", measured="19.97", status=models.ResultEnum.PASS,
                ),
                models.Dimension(
                    inspection_id=sample_inspection.id, n=3, characteristic="Thickness",
                    nominal="15.00", tolerance="±0.10", measured="15.12", status=models.ResultEnum.FAIL,
                ),
                models.Dimension(
                    inspection_id=sample_inspection.id, n=4, characteristic="Hole Diameter (x6)",
                    nominal="6.00", tolerance="±0.10", measured="5.98", status=models.ResultEnum.PASS,
                ),
            ]
        )

    db.commit()
    db.close()
    print("Seed complete.")
    print("Demo logins (password: qualtrion-demo):")
    for name, email, role, *_ in users_data:
        print(f"  {role.value:10s} {email}")


if __name__ == "__main__":
    seed()
