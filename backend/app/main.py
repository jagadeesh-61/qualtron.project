from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import Base, engine
from app.routers import (
    ai_models,
    alerts,
    audit,
    auth,
    capa,
    dashboard,
    defects,
    inspections,
    plants,
    production,
    quality_gates,
    suppliers,
    tools,
    users,
)

app = FastAPI(title="Qualtrion API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    Base.metadata.create_all(bind=engine)


@app.get("/api/health", tags=["health"])
def health_check():
    return {"status": "ok"}


for router in (
    auth.router,
    users.router,
    plants.router,
    production.router,
    inspections.router,
    defects.router,
    quality_gates.router,
    capa.router,
    tools.router,
    suppliers.router,
    ai_models.router,
    alerts.router,
    audit.router,
    dashboard.router,
):
    app.include_router(router)
