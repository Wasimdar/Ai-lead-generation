"""
API router for web crawler and vector database operations.
"""
from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import List
import json
import numpy as np
from app.schemas.crawler import (
    CrawlRequest,
    CrawlResponse,
    VectorSearchRequest,
    VectorSearchResponse,
    VectorSearchResult,
)
from app.models.company_data import CompanyData, HAS_PGVECTOR
from app.utils.database import get_db
from app.services.crawler_service import crawler_service
from app.services.embedding_service import embedding_service

router = APIRouter()


def _cosine_similarity(vec1: List[float], vec2: List[float]) -> float:
    """Calculate cosine similarity between two vectors."""
    if len(vec1) != len(vec2):
        return 0.0
    
    dot_product = sum(a * b for a, b in zip(vec1, vec2))
    magnitude1 = sum(a * a for a in vec1) ** 0.5
    magnitude2 = sum(b * b for b in vec2) ** 0.5
    
    if magnitude1 == 0 or magnitude2 == 0:
        return 0.0
    
    return dot_product / (magnitude1 * magnitude2)


def _convert_to_pgvector_format(embedding: List[float]):
    """Convert embedding list to format suitable for pgvector."""
    if HAS_PGVECTOR:
        # pgvector accepts lists/arrays directly
        return embedding
    else:
        # Fallback: return as list
        return embedding


@router.post("/crawl", response_model=CrawlResponse)
async def crawl_company_url(
    request: CrawlRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """
    Crawl a company URL, extract content, and optionally generate embeddings.
    Stores data in database with vector embeddings.
    """
    try:
        # Check if already crawled
        existing = (
            db.query(CompanyData)
            .filter(CompanyData.company_url == request.url)
            .first()
        )
        
        if existing and existing.crawl_status == "completed":
            # Return existing data
            return CrawlResponse(
                id=existing.id,
                company_url=existing.company_url,
                company_name=existing.company_name or "",
                title=existing.title or "",
                content=existing.content or "",
                content_type=existing.content_type,
                page_count=existing.page_count,
                word_count=existing.word_count,
                crawled_at=existing.crawled_at.isoformat(),
                crawl_status=existing.crawl_status,
                embedding_generated=existing.embedding is not None,
            )
        
        # Perform crawl
        crawl_result = crawler_service.crawl_url(request.url, max_depth=request.max_depth)
        
        # Create or update database record
        if existing:
            company_data = existing
        else:
            company_data = CompanyData()
        
        company_data.company_url = crawl_result["company_url"]
        company_data.company_name = crawl_result.get("company_name", "")
        company_data.title = crawl_result.get("title", "")
        company_data.content = crawl_result.get("content", "")
        company_data.content_type = crawl_result.get("content_type", "website")
        company_data.page_count = crawl_result.get("page_count", 0)
        company_data.word_count = crawl_result.get("word_count", 0)
        company_data.crawl_status = crawl_result.get("crawl_status", "completed")
        company_data.error_message = crawl_result.get("error_message")
        
        # Generate embedding if requested
        embedding_generated = False
        if request.generate_embeddings and crawl_result.get("crawl_status") == "completed":
            content_for_embedding = crawl_result.get("content", "")
            if content_for_embedding:
                embedding = embedding_service.generate_embedding(content_for_embedding)
                if embedding:
                    # Store embedding in pgvector format
                    company_data.embedding = _convert_to_pgvector_format(embedding)
                    embedding_generated = True
        
        db.add(company_data)
        db.commit()
        db.refresh(company_data)
        
        return CrawlResponse(
            id=company_data.id,
            company_url=company_data.company_url,
            company_name=company_data.company_name or "",
            title=company_data.title or "",
            content=company_data.content or "",
            content_type=company_data.content_type,
            page_count=company_data.page_count,
            word_count=company_data.word_count,
            crawled_at=company_data.crawled_at.isoformat(),
            crawl_status=company_data.crawl_status,
            error_message=company_data.error_message,
            embedding_generated=embedding_generated,
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Crawl failed: {str(e)}")


@router.post("/search", response_model=VectorSearchResponse)
async def vector_search(
    request: VectorSearchRequest,
    db: Session = Depends(get_db),
):
    """
    Search company data using vector similarity.
    Generates embedding for query and finds similar company data.
    """
    try:
        # Generate embedding for query
        query_embedding = embedding_service.generate_embedding(request.query)
        if not query_embedding:
            raise HTTPException(status_code=400, detail="Failed to generate query embedding")
        
        # Get all company data with embeddings
        all_data = db.query(CompanyData).filter(
            CompanyData.embedding.isnot(None),
            CompanyData.crawl_status == "completed",
        ).all()
        
        # Calculate similarities
        results_with_scores = []
        for data in all_data:
            try:
                stored_embedding = json.loads(data.embedding)
                similarity = _cosine_similarity(query_embedding, stored_embedding)
                
                if similarity >= request.threshold:
                    results_with_scores.append({
                        "data": data,
                        "similarity": similarity,
                    })
            except Exception as e:
                print(f"[Crawler] Error calculating similarity for {data.id}: {e}")
                continue
        
        # Sort by similarity descending
        results_with_scores.sort(key=lambda x: x["similarity"], reverse=True)
        
        # Format results
        search_results = []
        for item in results_with_scores[:request.limit]:
            data = item["data"]
            content_preview = (data.content or "")[:200] + "..." if len(data.content or "") > 200 else (data.content or "")
            
            search_results.append(
                VectorSearchResult(
                    id=data.id,
                    company_url=data.company_url,
                    company_name=data.company_name or "",
                    title=data.title or "",
                    content_preview=content_preview,
                    similarity_score=round(item["similarity"], 4),
                    crawled_at=data.crawled_at.isoformat(),
                )
            )
        
        return VectorSearchResponse(
            results=search_results,
            total_found=len(results_with_scores),
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Vector search failed: {str(e)}")


@router.get("/companies", response_model=List[CrawlResponse])
async def list_crawled_companies(
    limit: int = 50,
    db: Session = Depends(get_db),
):
    """List all crawled companies."""
    companies = (
        db.query(CompanyData)
        .order_by(CompanyData.crawled_at.desc())
        .limit(limit)
        .all()
    )
    
    return [
        CrawlResponse(
            id=c.id,
            company_url=c.company_url,
            company_name=c.company_name or "",
            title=c.title or "",
            content=c.content or "",
            content_type=c.content_type,
            page_count=c.page_count,
            word_count=c.word_count,
            crawled_at=c.crawled_at.isoformat(),
            crawl_status=c.crawl_status,
            error_message=c.error_message,
            embedding_generated=c.embedding is not None,
        )
        for c in companies
    ]


@router.delete("/companies/{company_id}")
async def delete_crawled_company(
    company_id: int,
    db: Session = Depends(get_db),
):
    """Delete a crawled company record."""
    company = db.query(CompanyData).filter(CompanyData.id == company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")
    
    db.delete(company)
    db.commit()
    
    return {"message": "Company data deleted successfully"}
