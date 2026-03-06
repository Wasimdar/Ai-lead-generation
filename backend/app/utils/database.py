from sqlalchemy import create_engine, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from app.config import settings

# PostgreSQL with pgvector - REQUIRED
if not settings.database_url:
    raise ValueError("DATABASE_URL environment variable is required. Set it to a PostgreSQL connection string.")

# Validate it's a PostgreSQL URL
if not settings.database_url.startswith(('postgresql://', 'postgresql+psycopg2://')):
    raise ValueError(f"Invalid database URL. Expected PostgreSQL URL, got: {settings.database_url}")

print(f"[Database] Connecting to PostgreSQL with pgvector: {settings.database_url.split('@')[1] if '@' in settings.database_url else '***'}")

engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def ensure_pgvector_extension(db):
    """Ensure pgvector extension is enabled in the database."""
    try:
        with db.begin():
            db.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        print("[Database] pgvector extension enabled")
    except Exception as e:
        print(f"[Database] Warning: Could not enable pgvector extension: {e}")
        print("[Database] Make sure pgvector is installed: CREATE EXTENSION vector;")