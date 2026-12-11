from fastapi import FastAPI
from db.database import init_db
from routers import store, reports

app = FastAPI(
    title="ShieldUp – Reports Storage API",
    description=(
        "Receives LSTM prediction results from the Permission Abuse Detection API, "
        "stores them in SQLite, and exposes daily & weekly reports per app."
    ),
    version="1.0.0",
)

# ── Startup ──────────────────────────────────────────────────────────────────
@app.on_event("startup")
def startup():
    init_db()


# ── Routers ──────────────────────────────────────────────────────────────────
app.include_router(store.router)
app.include_router(reports.router)


# ── Health check ─────────────────────────────────────────────────────────────
@app.get("/", tags=["Health"])
def root():
    return {"status": "running", "service": "ShieldUp Reports API"}
