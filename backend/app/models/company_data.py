"""
Database models for crawled company data with pgvector support.
"""
from sqlalchemy import Column, Integer, String, Text, DateTime
from sqlalchemy.dialects.postgresql import ARRAY, FLOAT
from datetime import datetime
from app.utils.database import Base

# Try to import pgvector, fallback to ARRAY if not available
try:
    from pgvector.sqlalchemy import Vector
    HAS_PGVECTOR = True
except ImportError:
    # Fallback: use ARRAY for development (but pgvector is required for production)
    Vector = None
    HAS_PGVECTOR = False
    print("[CompanyData] Warning: pgvector not installed. Install with: pip install pgvector")


class CompanyData(Base):
    """
    Stores crawled company website data with vector embeddings.
    Uses pgvector for semantic search (384-dimensional vectors).
    """
    __tablename__ = "company_data"

    id = Column(Integer, primary_key=True, index=True)
    company_url = Column(String, unique=True, index=True, nullable=False)
    company_name = Column(String, index=True)
    title = Column(String)  # Page title
    content = Column(Text)  # Extracted text content
    content_type = Column(String, default="website")  # website, blog, about, etc.
    
    # Vector embedding using pgvector (384 dimensions)
    # If pgvector is not available, falls back to ARRAY
    if HAS_PGVECTOR:
        embedding = Column(Vector(384), nullable=True, index=True)
    else:
        embedding = Column(ARRAY(FLOAT), nullable=True)  # Fallback
    
    # Metadata
    crawled_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    crawl_status = Column(String, default="pending")  # pending, completed, failed
    error_message = Column(Text, nullable=True)
    
    # Additional metadata
    page_count = Column(Integer, default=1)  # Number of pages crawled
    word_count = Column(Integer, default=0)
    language = Column(String, default="en")
