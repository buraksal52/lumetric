from fastapi import FastAPI

from app.api.analyses import router as analyses_router
from app.services.analysis_service import HORIZON_BASE
from app.stellar.horizon_client import HorizonClient
from app.storage.repository import InMemoryRepository


def default_fetch_factory(network: str):
    base = HORIZON_BASE[network]
    return HorizonClient(base).get_json, base


def create_app(repo=None, fetch_factory=None) -> FastAPI:
    app = FastAPI(title="Cost-to-Fake", version="0.0.0")
    app.state.repo = repo or InMemoryRepository()
    app.state.fetch_factory = fetch_factory or default_fetch_factory
    app.include_router(analyses_router)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
