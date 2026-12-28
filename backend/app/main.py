import hmac

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from stellar_sdk import SorobanServer

from app.api.analyses import router as analyses_router
from app.api.campaigns import router as campaigns_router
from app.core.glossary import build_glossary
from app.services.analysis_service import HORIZON_BASE
from app.stellar.horizon_client import HorizonClient
import logging
import os

from app.storage.sqlite_repository import SqliteRepository, path_from_url


def default_fetch_factory(network: str):
    base = HORIZON_BASE[network]
    return HorizonClient(base).get_json, base


INTERRUPTED = "interrupted: the server stopped before this analysis finished; start a new analysis with the same request"


def create_app(repo=None, fetch_factory=None, soroban_factory=None) -> FastAPI:
    app = FastAPI(title="Lumetric", version="0.0.0")
    app.state.repo = repo or SqliteRepository(path_from_url(os.environ.get("DATABASE_URL", "sqlite:///./lumetric.db")))
    interrupted = app.state.repo.fail_interrupted(INTERRUPTED)
    if interrupted:
        logging.getLogger(__name__).warning("marked %d interrupted analyses failed at startup", len(interrupted))
    app.state.fetch_factory = fetch_factory or default_fetch_factory
    app.state.soroban_factory = soroban_factory or (lambda url: SorobanServer(url))
    app.include_router(analyses_router)
    app.include_router(campaigns_router)

    @app.middleware("http")
    async def require_token(request: Request, call_next):
        """HARD-02: optional shared bearer token (API_TOKEN, read per request). /health stays open; /campaigns has its own mandatory token."""
        token = os.environ.get("API_TOKEN")
        path = request.url.path
        if token and path != "/health" and not path.startswith("/campaigns") and request.method != "OPTIONS":
            sent = request.headers.get("authorization", "")
            if not (sent.lower().startswith("bearer ") and hmac.compare_digest(sent[7:].strip().encode(), token.encode())):
                return JSONResponse({"detail": "missing or invalid bearer token"}, status_code=401, headers={"WWW-Authenticate": "Bearer"})
        return await call_next(request)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/glossary")
    def glossary() -> dict:
        """REPORT-03: what each displayed metric measures, how it is calculated, how to read it and what it does not mean."""
        return build_glossary()

    return app


app = create_app()
