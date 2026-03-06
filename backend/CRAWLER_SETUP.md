# Company Crawler & Vector Database Setup

## Overview

The company crawler system allows you to:
1. Crawl company websites and extract content
2. Generate vector embeddings using Ollama
3. Store data in PostgreSQL with pgvector for semantic search
4. Search company data using natural language queries

## Database Setup

### Option 1: PostgreSQL with pgvector (Recommended)

1. **Install PostgreSQL** (if not already installed):
   ```bash
   # Ubuntu/Debian
   sudo apt-get install postgresql postgresql-contrib
   
   # macOS
   brew install postgresql
   ```

2. **Install pgvector extension**:
   ```bash
   # Ubuntu/Debian
   sudo apt-get install postgresql-14-pgvector  # Adjust version as needed
   
   # Or build from source
   git clone --branch v0.5.0 https://github.com/pgvector/pgvector.git
   cd pgvector
   make
   sudo make install
   ```

3. **Create database and enable extension**:
   ```sql
   CREATE DATABASE ai_leads;
   \c ai_leads
   CREATE EXTENSION vector;
   ```

4. **Update `.env` file**:
   ```env
   POSTGRES_URL=postgresql://username:password@localhost:5432/ai_leads
   USE_PGVECTOR=true
   ```

### Option 2: SQLite (Default, for development)

SQLite is used by default. The system will work without PostgreSQL, but vector search will be limited to in-memory similarity calculations.

## Installation

1. **Install Python dependencies**:
   ```bash
   cd backend
   pip install -e .
   # Or
   pip install -r requirements.txt
   ```

2. **Required packages**:
   - `beautifulsoup4` - Web scraping
   - `lxml` - HTML parsing
   - `psycopg2-binary` - PostgreSQL adapter
   - `pgvector` - Vector extension (if using PostgreSQL)

## Usage

### API Endpoints

1. **Crawl a company URL**:
   ```bash
   POST /api/crawler/crawl
   {
     "url": "https://example.com",
     "max_depth": 1,
     "generate_embeddings": true
   }
   ```

2. **List crawled companies**:
   ```bash
   GET /api/crawler/companies?limit=50
   ```

3. **Vector search**:
   ```bash
   POST /api/crawler/search
   {
     "query": "AI consulting services",
     "limit": 10,
     "threshold": 0.5
   }
   ```

4. **Delete company data**:
   ```bash
   DELETE /api/crawler/companies/{id}
   ```

### Frontend UI

Navigate to `/crawler` in the application to:
- Paste company URLs and trigger crawls
- View all crawled companies
- Perform semantic searches
- Manage crawled data

## How It Works

1. **Crawling**: 
   - Extracts HTML content from company websites
   - Removes scripts, styles, navigation elements
   - Extracts metadata (title, description, company name)
   - Optionally crawls related pages (About, Services, etc.)

2. **Embedding Generation**:
   - Uses Ollama to generate 384-dimensional vectors
   - Falls back to hash-based embeddings if Ollama fails
   - Stores embeddings as JSON in database

3. **Vector Search**:
   - Generates embedding for search query
   - Calculates cosine similarity with stored embeddings
   - Returns most similar companies above threshold

## Notes

- **Embedding Model**: Currently uses Ollama's text generation API with a prompt-based approach. For production, consider using a dedicated embedding model.
- **Vector Dimensions**: Default is 384 dimensions. Adjust in `embedding_service.py` if needed.
- **Crawl Limits**: Maximum 5 pages per crawl, 50KB content per page (configurable in `crawler_service.py`).

## Troubleshooting

1. **Crawl fails**: Check URL accessibility, network connectivity, and robots.txt restrictions
2. **Embedding generation fails**: Verify Ollama is running and model is available
3. **PostgreSQL connection fails**: Check credentials, database exists, and pgvector extension is installed
