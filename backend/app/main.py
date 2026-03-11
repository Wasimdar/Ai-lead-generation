from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import leads, outreach, crawler, settings as settings_router
from app.config import settings
from app.utils.database import Base, engine, SessionLocal
from app.models import leads as leads_models
from app.models import company_data
from app.models import settings as settings_models

app = FastAPI(title="AI Lead Mining & Outreach API", version="1.0.0")

# CORS configuration (development): allow all origins/methods so Vite or any local UI can call the API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    """Initialize database and ensure pgvector extension is enabled."""
    from app.utils.database import ensure_pgvector_extension
    from sqlalchemy.orm import Session
    
    # Ensure pgvector extension is enabled
    db = SessionLocal()
    try:
        ensure_pgvector_extension(db)
    finally:
        db.close()
    
    # Create database tables if they don't exist
    Base.metadata.create_all(bind=engine)
    print("[Startup] Database tables created/verified")


app.include_router(leads.router, prefix="/api/leads", tags=["leads"])
app.include_router(outreach.router, prefix="/api/outreach", tags=["outreach"])
app.include_router(crawler.router, prefix="/api/crawler", tags=["crawler"])
app.include_router(settings_router.router, prefix="/api/settings", tags=["settings"])

@app.get("/")
async def root():
    return {"message": "AI Lead Mining & Outreach API"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)