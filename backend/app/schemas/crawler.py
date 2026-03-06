"""
Schemas for crawler API endpoints.
"""
from pydantic import BaseModel, HttpUrl
from typing import Optional, List
from datetime import datetime


class CrawlRequest(BaseModel):
    """Request to crawl a company URL."""
    url: str
    max_depth: int = 1  # How many related pages to crawl
    generate_embeddings: bool = True  # Whether to generate embeddings


class CrawlResponse(BaseModel):
    """Response from crawl operation."""
    id: int
    company_url: str
    company_name: str
    title: str
    content: str
    content_type: str
    page_count: int
    word_count: int
    crawled_at: str
    crawl_status: str
    error_message: Optional[str] = None
    embedding_generated: bool = False


class VectorSearchRequest(BaseModel):
    """Request to search company data using vector similarity."""
    query: str
    limit: int = 10
    threshold: float = 0.7  # Similarity threshold


class VectorSearchResult(BaseModel):
    """Result from vector search."""
    id: int
    company_url: str
    company_name: str
    title: str
    content_preview: str
    similarity_score: float
    crawled_at: str


class VectorSearchResponse(BaseModel):
    """Response from vector search."""
    results: List[VectorSearchResult]
    total_found: int
