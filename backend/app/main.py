from fastapi import FastAPI

from app.api.routes.assistant import router as assistant_router
from app.api.routes.business import router as business_router
from app.api.routes.fraud import router as fraud_router
from app.api.routes.transactions import router as transactions_router
from app.core.settings import get_settings
from app.db.session import init_db

settings = get_settings()
app = FastAPI(title=settings.app_name)


@app.on_event("startup")
def startup_init() -> None:
    init_db()


@app.get("/health")
def health() -> dict[str, str]:
    return {
        "status": "ok",
        "environment": settings.app_env,
        "vector_store": "pgvector" if settings.resolved_database_url else "in_memory",
    }


app.include_router(fraud_router, prefix=settings.api_prefix)
app.include_router(assistant_router, prefix=settings.api_prefix)
app.include_router(business_router, prefix=settings.api_prefix)
app.include_router(transactions_router, prefix=settings.api_prefix)
