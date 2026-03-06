# AI-Lead Miner: End-to-End Flow Chart

## 1. System Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          FRONTEND (React/TypeScript)                        │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  Dashboard | Lead Discovery | Lead Pipeline | Lead Detail          │   │
│  │  Outreach | Company Crawler | Settings                             │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────────┘
                                    ↕
                           HTTP/REST API Calls
                                    ↕
┌─────────────────────────────────────────────────────────────────────────────┐
│                      BACKEND (FastAPI/Python)                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐                     │
│  │  /api/leads  │  │ /api/crawler │  │/api/outreach │                     │
│  └──────────────┘  └──────────────┘  └──────────────┘                     │
│         ↕                 ↕                    ↕                            │
│  ┌──────────────────────────────────────────────────────┐                 │
│  │              AI Services & Business Logic            │                 │
│  │  ├─ Lead Discovery Agent (LangGraph)                 │                 │
│  │  ├─ Outreach Agent (Email Generation)                │                 │
│  │  ├─ AI Agents (Ollama Integration)                   │                 │
│  │  ├─ Crawler Service (Web Scraping)                   │                 │
│  │  ├─ Embedding Service (Vector DB)                    │                 │
│  │  ├─ News Service                                      │                 │
│  │  ├─ Serper Service (Google Search)                   │                 │
│  │  └─ LinkedIn Service                                  │                 │
│  └──────────────────────────────────────────────────────┘                 │
│         ↕                                                                   │
│  ┌──────────────────────────────────────────────────────┐                 │
│  │           Data Layer (PostgreSQL + pgvector)         │                 │
│  │  ├─ Companies Table                                   │                 │
│  │  ├─ Leads Table                                       │                 │
│  │  ├─ Outreach Emails Table                            │                 │
│  │  ├─ Company Data (with Vector Embeddings)            │                 │
│  │  └─ Company Intelligence                              │                 │
│  └──────────────────────────────────────────────────────┘                 │
└─────────────────────────────────────────────────────────────────────────────┘
                                    ↕
            ┌──────────┬───────────┬─────────────┐
            ↓          ↓           ↓             ↓
        Ollama    Serper API   LinkedIn    News API
        (Local AI) (Google Search) API
```

---

## 2. Lead Discovery Flow

```
┌─────────────────────────────────────┐
│   User: Dashboard / Lead Discovery  │
│   Search Parameters:                │
│   - Industries                       │
│   - Geography                        │
│   - Company Size                     │
│   - AI Readiness Signals             │
└────────────────┬────────────────────┘
                 │
                 ↓
┌──────────────────────────────────────┐
│  Frontend: LeadDiscovery Component    │
│  Collects search criteria             │
└────────────────┬─────────────────────┘
                 │
                 ↓ POST /api/leads/search
         ┌───────────────────┐
         │  Backend Router   │
         │  leads.py         │
         └────────┬──────────┘
                  │
                  ↓
    ┌─────────────────────────────────┐
    │  Lead Discovery Agent (LangGraph)│
    │  Multi-step Agentic Workflow:    │
    │                                  │
    │  1. Search Companies             │
    │  2. Analyze Signals              │
    │  3. Qualify Leads                │
    │  4. Extract Contacts             │
    └──────┬────────┬────────┬────────┘
           │        │        │
           ↓        ↓        ↓
    ┌─────────┐ ┌──────────┐ ┌──────────┐
    │  Serper │ │ Ollama   │ │LinkedIn  │
    │ Service │ │ Service  │ │ Service  │
    │(Search) │ │  (AI)    │ │(Contact) │
    └────┬────┘ └────┬─────┘ └────┬─────┘
         │           │            │
         └─────┬─────┴────────────┘
               │ Aggregated Data
               ↓
    ┌────────────────────────────┐
    │  Process Results:          │
    │  - Filter Real Companies   │
    │  - Identify Decision Makers│
    │  - Score AI Readiness      │
    │  - Extract Email Patterns  │
    └────────────┬───────────────┘
                 │
                 ↓ Save to DB
    ┌────────────────────────────┐
    │  PostgreSQL Database:      │
    │  Companies Table           │
    │  Leads Table               │
    │  OutreachEmail Table       │
    └────────────┬───────────────┘
                 │
                 ↓ Return Response
    ┌────────────────────────────┐
    │  Frontend: Display Results │
    │  - Company List            │
    │  - Signals & Scores        │
    │  - Decision Makers         │
    │  - Contacts                │
    └────────────────────────────┘
```

---

## 3. Company Crawler Flow

```
┌────────────────────────────────┐
│   User: Company Crawler Page   │
│   Input: URL to Crawl          │
│   Options: Generate Embeddings │
└─────────────┬──────────────────┘
              │
              ↓
┌──────────────────────────────────┐
│  Frontend: CompanyCrawler         │
│  Component                        │
└──────────────┬───────────────────┘
               │
               ↓ POST /api/crawler/crawl
        ┌──────────────────┐
        │ Backend Router   │
        │ crawler.py       │
        └─────────┬────────┘
                  │
                  ↓
    ┌─────────────────────────────┐
    │  1. Check if Already Crawled│
    │     (Return Cache if yes)    │
    └──────────────┬──────────────┘
                   │
                   ↓ (if new)
    ┌──────────────────────────────┐
    │  Crawler Service             │
    │  - Fetch URL Content          │
    │  - Extract Title, Meta        │
    │  - Parse Text Content         │
    │  - Count Pages & Words        │
    │  - Identify Company Name      │
    └──────────────┬────────────────┘
                   │
                   ↓ (if embedding requested)
    ┌──────────────────────────────┐
    │  Embedding Service           │
    │  - Generate Vector Embedding │
    │    (from crawled content)    │
    │  - Normalize & Store         │
    └──────────────┬────────────────┘
                   │
                   ↓ Save to DB
    ┌──────────────────────────────┐
    │  PostgreSQL + pgvector       │
    │  CompanyData Table:          │
    │  - URL, Name, Title          │
    │  - Content                    │
    │  - Word Count, Page Count     │
    │  - Vector Embedding          │
    │  - Crawl Status              │
    └──────────────┬────────────────┘
                   │
                   ↓ Return Response
    ┌──────────────────────────────┐
    │  Frontend: Display           │
    │  - Crawled Content Summary   │
    │  - Stats & Metadata          │
    │  - Embedding Status          │
    └──────────────────────────────┘
```

---

## 4. Vector Search Flow

```
┌──────────────────────┐
│   User Query Search  │
│   (Text Input)       │
└─────────────┬────────┘
              │
              ↓ POST /api/crawler/search
        ┌──────────────────┐
        │ Backend Router   │
        │ crawler.py       │
        └──────┬───────────┘
               │
               ↓
    ┌──────────────────────────────┐
    │  Embedding Service           │
    │  Generate Query Embedding    │
    │  Convert text → vector       │
    └──────────────┬───────────────┘
                   │
                   ↓
    ┌──────────────────────────────┐
    │  PostgreSQL pgvector         │
    │  Vector Similarity Search    │
    │  Query: SELECT * WHERE       │
    │  embedding <-> query_vector  │
    │  ORDER BY similarity DESC    │
    │  LIMIT top_k                 │
    └──────────────┬───────────────┘
                   │
                   ↓
    ┌──────────────────────────────┐
    │  Return Similarity Results:  │
    │  - Company Name              │
    │  - URL                        │
    │  - Content Excerpt           │
    │  - Similarity Score          │
    └──────────────────────────────┘
```

---

## 5. Outreach & Email Generation Flow

```
┌─────────────────────────────────┐
│   User: Outreach Page           │
│   Select Lead / Company         │
│   Define Angle & Context        │
└────────────────┬────────────────┘
                 │
                 ↓
┌─────────────────────────────────┐
│  Frontend: EmailGenerator         │
│  Component                        │
└────────────────┬────────────────┘
                 │
                 ↓ POST /api/outreach/generate
        ┌─────────────────────┐
        │  Backend Router     │
        │  outreach.py        │
        └──────────┬──────────┘
                   │
                   ├─→ 1. Fetch Our Company Data
                   │      (from crawler DB)
                   │
                   ├─→ 2. Company Fit Analysis
                   │   ┌─────────────────────┐
                   │   │ Outreach Agent      │
                   │   │ - Analyze Lead Fit  │
                   │   │ - Score Relevance   │
                   │   │ - Identify Pain     │
                   │   │   Points            │
                   │   └─────────────────────┘
                   │      ↓ (uses Ollama AI)
                   │      Ollama Service
                   │      (LLM Analysis)
                   │
                   ├─→ 3. Generate Email
                   │   ┌─────────────────────┐
                   │   │ Outreach Agent      │
                   │   │ LLM Prompt:         │
                   │   │ - Our Company Data  │
                   │   │ - Lead Profile      │
                   │   │ - Company Fit       │
                   │   │ - Tone/Style        │
                   │   └─────────────────────┘
                   │      ↓ (uses Ollama AI)
                   │      Ollama Service
                   │      (Email Generation)
                   │
                   └─→ 4. Return Email Draft
                      ┌─────────────────────┐
                      │ Response:           │
                      │ - Subject Line      │
                      │ - Email Body        │
                      │ - Personalization   │
                      │ - CTA               │
                      └─────────────────────┘
                         ↓
         ┌─────────────────────────────────┐
         │  Frontend: Display Email Draft   │
         │  - Preview & Edit                │
         │  - Approve / Reject              │
         │  - Send or Save for Later        │
         └─────────────────────────────────┘
```

---

## 6. Outreach Action & Send Flow

```
┌──────────────────────────┐
│   User: Reviews Email    │
│   Clicks: Send / Save    │
└────────────┬─────────────┘
             │
             ↓ POST /api/outreach/send
     ┌──────────────────┐
     │  Backend Router  │
     │  outreach.py     │
     └─────────┬────────┘
               │
               ├─→ Log Action
               │   (Send/Save/Approve)
               │
               ├─→ Save to DB
               │   OutreachEmail Table:
               │   - Lead ID
               │   - Subject
               │   - Body
               │   - Status (Draft/Sent)
               │   - Timestamp
               │
               ├─→ (Optional) Send via API
               │   - SMTP Integration
               │   - CRM Export
               │   - Webhook Trigger
               │
               └─→ Return Response
                  Status: Success/Error
                  │
                  ↓
    ┌──────────────────────────┐
    │  Frontend: Confirmation   │
    │  - Show Status            │
    │  - Update Lead Pipeline   │
    │  - Log Activity           │
    └──────────────────────────┘
```

---

## 7. Lead Pipeline & Details View Flow

```
┌────────────────────────────┐
│  User: Lead Pipeline Page  │
│  View All Leads            │
└─────────────┬──────────────┘
              │
              ↓ GET /api/leads/
       ┌──────────────────┐
       │  Backend Router  │
       │  leads.py        │
       └─────────┬────────┘
                 │
                 ↓
    ┌────────────────────────────┐
    │  Query Database            │
    │  - All Leads               │
    │  - With Status/Signals     │
    │  - With Contact Info       │
    │  - With Score              │
    └────────────┬───────────────┘
                 │
                 ↓
    ┌────────────────────────────┐
    │  Return Lead List with:    │
    │  - Company Name            │
    │  - Contact Info            │
    │  - AI Readiness Score      │
    │  - Signals                 │
    │  - Status                  │
    │  - Last Activity           │
    └────────────────────────────┘
```

---

## 8. Lead Detail & Interaction Flow

```
┌──────────────────────────┐
│  User: Click Lead Card   │
│  Navigate to Detail View │
└──────────────┬───────────┘
               │
               ↓
┌──────────────────────────────┐
│  Frontend: LeadDetail Page   │
│  Displays:                   │
│  - Company Info              │
│  - Contacts                  │
│  - AI Signals                │
│  - Interaction History       │
│  - Recommended Actions       │
└──────────────┬───────────────┘
               │
               ↓ GET /api/leads/{id}
       ┌──────────────────┐
       │ Backend Router   │
       │ leads.py         │
       └─────────┬────────┘
                 │
                 ├─→ Query Lead Details
                 ├─→ Query Associated Contacts
                 ├─→ Get Interaction History
                 ├─→ Get AI Signals/Scores
                 └─→ Return Enriched Data
                    │
                    ↓
    ┌──────────────────────────┐
    │  Display Full Lead Info  │
    │  with Options to:        │
    │  - Update Intelligence   │
    │  - Generate Outreach     │
    │  - Add Notes             │
    │  - Change Status         │
    └──────────────────────────┘
```

---

## 9. Dashboard Overview Flow

```
┌────────────────────────────┐
│   User: Dashboard Page     │
│   (Home/Overview)          │
└─────────────┬──────────────┘
              │
              ↓
┌──────────────────────────────┐
│  Frontend: Dashboard         │
│  Component                   │
└──────────────┬───────────────┘
               │ Fetch Multiple Stats
               │
       ┌───────┴────────────────────┐
       │                            │
       ↓                            ↓
GET /api/leads/stats      GET /api/leads/
       │                            │
       ├─ Total Leads              ├─ Recent Leads
       ├─ High Priority            ├─ Top Performers
       ├─ Outreach Sent            └─ Status Breakdown
       ├─ MQL Qualified
       ├─ Conversion Rate
       └─ Pipeline Value
               │                    │
               └────────┬───────────┘
                        │
                        ↓
        ┌───────────────────────────────┐
        │  Display Dashboard Widgets:   │
        │  - Stat Cards                 │
        │  - Lead Quality Gauge         │
        │  - Pipeline Chart             │
        │  - Recent Activity Feed       │
        │  - RAG Indicator              │
        └───────────────────────────────┘
```

---

## 10. Data Models & Relationships

```
┌──────────────────────────┐
│      PostgreSQL DB       │
└──────────────────────────┘
         │        │
         ↓        ↓
    ┌─────────────────────────────────┐
    │      Companies Table            │
    │  - id (PK)                      │
    │  - name                         │
    │  - industry                     │
    │  - size                         │
    │  - website_url                  │
    │  - created_at                   │
    └────────────┬────────────────────┘
                 │ 1:Many
                 ↓
    ┌──────────────────────────────────┐
    │      Leads Table                 │
    │  - id (PK)                       │
    │  - company_id (FK)               │
    │  - contact_name                  │
    │  - email                         │
    │  - title/role                    │
    │  - ai_readiness_score            │
    │  - signals (JSONB)               │
    │  - status                        │
    │  - created_at                    │
    └──────────────┬────────────────────┘
                   │ 1:Many
                   ↓
    ┌──────────────────────────────────┐
    │   OutreachEmail Table            │
    │  - id (PK)                       │
    │  - lead_id (FK)                  │
    │  - subject                       │
    │  - body                          │
    │  - status (Draft/Sent/Replied)   │
    │  - sent_at                       │
    └──────────────────────────────────┘

    ┌──────────────────────────────────┐
    │    CompanyData Table             │
    │  (Crawled Data with Embeddings)  │
    │  - id (PK)                       │
    │  - company_url                   │
    │  - company_name                  │
    │  - title                         │
    │  - content (TEXT)                │
    │  - embedding (pgvector)          │
    │  - word_count                    │
    │  - crawl_status                  │
    │  - crawled_at                    │
    └──────────────────────────────────┘

    ┌──────────────────────────────────┐
    │ CompanyIntelligence Table        │
    │  - id (PK)                       │
    │  - company_id (FK)               │
    │  - news_summary                  │
    │  - industry_trends               │
    │  - ai_adoption_signals           │
    │  - decision_maker_profile        │
    │  - updated_at                    │
    └──────────────────────────────────┘
```

---

## 11. AI Services Integration

```
┌─────────────────────────────────────────────────────────────────┐
│                    AI Services Layer                             │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  Ollama Service (Local LLM)                              │  │
│  │  - Query local Ollama instance                           │  │
│  │  - Prompt engineering for AI agents                      │  │
│  │  - Company analysis & scoring                            │  │
│  │  - Email generation                                      │  │
│  │  - Signal detection                                      │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  Serper Service (Google Search)                          │  │
│  │  - Search for companies by industry/geography            │  │
│  │  - Get company snippets & URLs                           │  │
│  │  - Search for decision makers                            │  │
│  │  - Industry news & trends                                │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  LinkedIn Service                                        │  │
│  │  - Search for decision makers                            │  │
│  │  - Get LinkedIn profiles                                 │  │
│  │  - Extract contact info                                  │  │
│  │  - Verify email addresses                                │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  News Service                                            │  │
│  │  - Fetch latest company news                             │  │
│  │  - Extract AI-related announcements                      │  │
│  │  - Track industry trends                                 │  │
│  │  - Identify business signals                             │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  Embedding Service (Vector Store)                        │  │
│  │  - Generate embeddings from text                         │  │
│  │  - Store in pgvector                                     │  │
│  │  - Perform semantic search                               │  │
│  │  - Find similar companies                                │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  RAG Service (Retrieval-Augmented Generation)            │  │
│  │  - Retrieve relevant crawled data                        │  │
│  │  - Augment prompts with context                          │  │
│  │  - Improve AI response accuracy                          │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  AI Agents (LangGraph Framework)                         │  │
│  │  - Lead Discovery Agent                                  │  │
│  │  - Outreach Agent                                        │  │
│  │  - Multi-step workflows                                  │  │
│  │  - Agentic loops & reasoning                             │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## 12. User Journey Map

```
┌─────────────────────────────────────────────────────────────────┐
│                      USER JOURNEYS                               │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  Journey 1: Discover New Leads                                  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │ 1. Dashboard (Overview of pipeline)                      │  │
│  │ 2. Lead Discovery (Search criteria)                      │  │
│  │ 3. Review Results (AI-scored companies)                  │  │
│  │ 4. Lead Detail (Deep dive into company)                  │  │
│  │ 5. Outreach (Prepare email)                              │  │
│  │ 6. Send (Track status)                                   │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                  │
│  Journey 2: Research Company Context                            │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │ 1. Company Crawler (Input company URL)                   │  │
│  │ 2. Crawl & Parse (Extract content)                       │  │
│  │ 3. Generate Embeddings (Semantic indexing)               │  │
│  │ 4. Vector Search (Find similar companies)                │  │
│  │ 5. Use Context in Outreach (Personalize emails)          │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                  │
│  Journey 3: Manage Lead Pipeline                                │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │ 1. Dashboard (View KPIs)                                 │  │
│  │ 2. Lead Pipeline (See all leads)                         │  │
│  │ 3. Lead Detail (Update status/notes)                     │  │
│  │ 4. Track Interactions (View outreach history)            │  │
│  │ 5. Export (CRM integration)                              │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                  │
│  Journey 4: Optimize Outreach                                   │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │ 1. Outreach Page (Select lead)                           │  │
│  │ 2. Company Fit Analysis (AI evaluates relevance)         │  │
│  │ 3. Email Generation (AI creates personalized email)      │  │
│  │ 4. Draft Review (Edit if needed)                         │  │
│  │ 5. Send/Schedule (Dispatch or queue)                     │  │
│  │ 6. Track Replies (Monitor engagement)                    │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## 13. Technology Stack

```
Frontend:
├─ React 18
├─ TypeScript
├─ Vite (Build Tool)
├─ Tailwind CSS (Styling)
├─ shadcn/ui (Component Library)
└─ React Router (Navigation)

Backend:
├─ FastAPI (Framework)
├─ Python 3.x
├─ SQLAlchemy (ORM)
├─ Pydantic (Validation)
└─ LangGraph (AI Agents)

AI/ML:
├─ Ollama (Local LLM)
├─ LangGraph (Multi-step workflows)
├─ Embedding Models
└─ Vector Store (pgvector)

Data:
├─ PostgreSQL (Database)
├─ pgvector (Vector Extension)
└─ SQLite (Optional: local cache)

External APIs:
├─ Google Serper (Search)
├─ LinkedIn API (Profiles)
├─ News APIs
└─ SMTP (Email)

Infrastructure:
├─ Docker (Containerization)
├─ Uvicorn (ASGI Server)
└─ Node.js/Bun (Package Management)
```

---

## 14. Key Features & Workflows

| Feature | Trigger | Process | Output |
|---------|---------|---------|--------|
| **Lead Discovery** | User searches criteria | Serper API + Ollama AI analysis + LinkedIn lookup | Scored company list with contacts |
| **Company Crawler** | User inputs URL | Crawl website, extract content, generate embeddings | Stored company data with vector index |
| **Vector Search** | User searches text | Generate query embedding, similarity search | Similar companies ranked by relevance |
| **Email Generation** | User selects lead | Company fit analysis + Ollama LLM + context | Personalized email draft |
| **Lead Qualification** | AI agent workflow | Multi-step analysis of signals | MQL score, readiness assessment |
| **Contact Identification** | Search companies | LinkedIn + Serper + email pattern matching | Decision maker profiles + emails |
| **RAG Enhancement** | Outreach context needed | Retrieve crawled data + augment prompts | Context-aware AI responses |
| **Pipeline Management** | User navigates | Query lead database, calculate stats | Lead list, KPIs, activity feed |

---

## 15. Error Handling & Fallbacks

```
┌────────────────────────────────────────────────────┐
│      Error Handling & Fallback Strategies          │
├────────────────────────────────────────────────────┤
│                                                    │
│  External API Failure (Serper/LinkedIn):          │
│  └─ Fallback: Use cached results or skip step     │
│                                                    │
│  Ollama Service Down:                             │
│  └─ Fallback: Return generic templates            │
│                                                    │
│  Crawler Timeout/Error:                           │
│  └─ Fallback: Return error, suggest alternative   │
│                                                    │
│  Embedding Generation Failed:                     │
│  └─ Fallback: Continue without vector search      │
│                                                    │
│  Database Connection Error:                       │
│  └─ Fallback: Retry with exponential backoff      │
│                                                    │
│  Invalid Input:                                   │
│  └─ Fallback: Return 400 Bad Request              │
│                                                    │
│  Rate Limiting:                                   │
│  └─ Fallback: Queue request or suggest later      │
│                                                    │
└────────────────────────────────────────────────────┘
```

---

## 16. Performance Optimization

```
Caching Strategy:
├─ Database: Crawled URLs cached to avoid re-crawl
├─ Embeddings: Reuse vector embeddings for similar queries
├─ Search Results: Cache Serper API responses
└─ Email Templates: Cache generated templates

Async/Concurrency:
├─ Background tasks for long operations
├─ Parallel API calls (Serper + LinkedIn + News)
├─ Async database queries
└─ Non-blocking email generation

Query Optimization:
├─ Vector similarity indexes (pgvector)
├─ Full-text search for content
├─ Indexed foreign keys & frequently queried fields
└─ Pagination for large result sets
```

---

## Summary: Request-Response Lifecycle

```
1. User initiates action in frontend
   ↓
2. Frontend makes HTTP request to backend API endpoint
   ↓
3. Backend router receives request
   ↓
4. Business logic processes:
   - Validates input
   - Queries database
   - Calls external APIs (Serper, LinkedIn, etc.)
   - Runs AI analysis (Ollama)
   - Augments with context (RAG)
   - Updates database
   ↓
5. Backend returns structured response
   ↓
6. Frontend receives & renders data
   ↓
7. User sees results & can take next action
   ↓
8. Cycle repeats...
```

---

This end-to-end flowchart demonstrates how AI-Lead Miner orchestrates multiple services (web scraping, search APIs, LLMs, vector databases) to discover qualified leads, analyze company fit, and generate personalized outreach—all through an intuitive web interface.
