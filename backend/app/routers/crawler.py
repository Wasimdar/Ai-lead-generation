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
    DiscoverLinksRequest,
    DiscoverLinksResponse,
    DiscoveredLink,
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
        # Check if already crawled (cache only for simple domain crawls).
        # When the user passes selected_urls, we always run a fresh crawl so that
        # each selected URL can be saved as its own row.
        existing = (
            db.query(CompanyData)
            .filter(CompanyData.company_url == request.url)
            .first()
        )
        
        if (not request.selected_urls) and existing and existing.crawl_status == "completed":
            # Return existing data for plain domain crawl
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
        crawl_result = crawler_service.crawl_url(
            request.url, 
            max_depth=request.max_depth,
            selected_urls=request.selected_urls
        )
        
        # If selected_urls provided, save one row per URL; otherwise save combined result
        if request.selected_urls and crawl_result.get("pages"):
            # Save one database row per URL
            saved_records = []
            pages = crawl_result.get("pages", [])
            
            print(f"[Crawler] Saving {len(pages)} individual pages to database")
            
            for page_data in pages:
                page_url = page_data.get("url", "")
                
                # Check if this specific URL already exists
                existing_page = (
                    db.query(CompanyData)
                    .filter(CompanyData.company_url == page_url)
                    .first()
                )
                
                if existing_page and existing_page.crawl_status == "completed":
                    # Skip if already crawled
                    print(f"[Crawler] Skipping already crawled: {page_url}")
                    saved_records.append(existing_page)
                    continue
                
                # Create new record for this page
                if existing_page:
                    company_data = existing_page
                else:
                    company_data = CompanyData()
                
                company_data.company_url = page_url
                company_data.company_name = page_data.get("metadata", {}).get("company_name") or crawl_result.get("company_name", "")
                company_data.title = page_data.get("title", "")
                company_data.content = page_data.get("content", "")
                company_data.content_type = "website"
                company_data.page_count = 1  # Each page is one page
                company_data.word_count = page_data.get("word_count", 0)
                company_data.crawl_status = "completed"
                
                # Generate embedding if requested
                if request.generate_embeddings and page_data.get("content"):
                    embedding = embedding_service.generate_embedding(page_data.get("content", ""))
                    if embedding:
                        company_data.embedding = _convert_to_pgvector_format(embedding)
                
                db.add(company_data)
                saved_records.append(company_data)
            
            db.commit()
            
            # Refresh all records
            for record in saved_records:
                db.refresh(record)
            
            # Return the first record as the response (or create a summary)
            first_record = saved_records[0] if saved_records else None
            if first_record:
                return CrawlResponse(
                    id=first_record.id,
                    company_url=first_record.company_url,
                    company_name=first_record.company_name or "",
                    title=first_record.title or "",
                    content=first_record.content or "",
                    content_type=first_record.content_type,
                    page_count=len(saved_records),  # Total pages saved
                    word_count=sum(r.word_count for r in saved_records),
                    crawled_at=first_record.crawled_at.isoformat(),
                    crawl_status="completed",
                    embedding_generated=first_record.embedding is not None,
                )
        else:
            # Original behavior: save combined result as single row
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
            raise HTTPException(
                status_code=400,
                detail="Failed to generate query embedding",
            )
        
        # Get all company data with embeddings
        all_data = db.query(CompanyData).filter(
            CompanyData.embedding.isnot(None),
            CompanyData.crawl_status == "completed",
        ).all()
        
        # Calculate similarities
        results_with_scores = []
        for data in all_data:
            try:
                raw = data.embedding

                # Normalise embedding format:
                # - If stored as JSON string, json.loads
                # - If stored as list/tuple/pgvector, use directly
                if isinstance(raw, str):
                    stored_embedding = json.loads(raw)
                elif hasattr(raw, "tolist"):
                    # pgvector or numpy-style object
                    stored_embedding = list(raw.tolist())
                else:
                    stored_embedding = list(raw)

                similarity = _cosine_similarity(query_embedding, stored_embedding)

                if similarity >= request.threshold:
                    results_with_scores.append(
                        {
                            "data": data,
                            "similarity": similarity,
                        }
                    )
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
    limit: int = 500,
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


@router.post("/discover", response_model=DiscoverLinksResponse)
async def discover_links(
    request: DiscoverLinksRequest,
):
    """
    Discover links from a domain using sitemap or page links.
    Returns a list of URLs that can be selected for crawling.
    """
    try:
        result = crawler_service.discover_links(
            url=request.url,
            use_sitemap=request.use_sitemap,
            max_links=request.max_links,
        )
        
        return DiscoverLinksResponse(
            domain=result["domain"],
            links=[DiscoveredLink(**link) for link in result["links"]],
            total_found=result["total_found"],
            source=result["source"],
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Link discovery failed: {str(e)}")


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
