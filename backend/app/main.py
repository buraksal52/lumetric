from fastapi import FastAPI

app = FastAPI(title="Cost-to-Fake", version="0.0.0")


@app.get("/health")
def health() -> dict[str, str]:
    """Skeleton liveness check only. No analysis endpoints exist yet."""
    return {"status": "ok"}
