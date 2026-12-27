from fastapi import FastAPI
from stellar_sdk import SorobanServer

from app.api.analyses import router as analyses_router
from app.api.campaigns import router as campaigns_router
from app.services.analysis_service import HORIZON_BASE
from app.stellar.horizon_client import HorizonClient
import os

from app.storage.sqlite_repository import SqliteRepository, path_from_url


def default_fetch_factory(network: str):
    base = HORIZON_BASE[network]
    return HorizonClient(base).get_json, base


def create_app(repo=None, fetch_factory=None, soroban_factory=None) -> FastAPI:
    app = FastAPI(title="Cost-to-Fake", version="0.0.0")
    app.state.repo = repo or SqliteRepository(path_from_url(os.environ.get("DATABASE_URL", "sqlite:///./cost_to_fake.db")))
    app.state.fetch_factory = fetch_factory or default_fetch_factory
    app.state.soroban_factory = soroban_factory or (lambda url: SorobanServer(url))
    app.include_router(analyses_router)
    app.include_router(campaigns_router)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
