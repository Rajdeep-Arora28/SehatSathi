from fastapi import FastAPI

app = FastAPI(title="SehatSathi API", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    """Return a basic liveness response."""
    return {"status": "ok", "service": "sehatsaathi-api"}
