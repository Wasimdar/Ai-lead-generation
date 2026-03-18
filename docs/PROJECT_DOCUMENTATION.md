# AI Lead — End-to-End Project Documentation

> **Audience:** Developers, product managers, new team members, stakeholders.  
> **Assumptions:** Where the repository does not define behavior (e.g. production CI/CD, multi-tenant auth), assumptions are called out explicitly in *Italics*.

---

## 1. Project Overview

### 1.1 Purpose

**AI Lead** (internal name: *AI Lead Mining & Outreach*) is a full-stack application that helps sales and growth teams **discover B2B companies**, **qualify them with AI-driven signals and MQL scoring**, **identify decision-makers**, and **run personalized email outreach** with optional CRM sync and engagement tracking.

### 1.2 Problem It Solves

| Pain point | How AI Lead addresses it |
|------------|---------------------------|
| Manual prospect research is slow | Serper-powered discovery + LangGraph/Ollama agents for qualification and angles |
| Generic outreach | AI-generated emails using company fit, crawled “our company” context, and pain points |
| No single pipeline view | Dashboard, discovery, pipeline, lead detail, and outreach flows in one UI |
| CRM double-entry | HubSpot / Pipedrive export when CRM is connected in settings |

### 1.3 Key Features

- **Lead discovery** — Filters: industry, geography, company size, intent signals, cities; persists companies + `company_intelligence`.
- **AI qualification** — Signals, MQL score/tag, outreach angle, industry insight, pain points, suggested use cases, decision-maker hints.
- **Human-in-the-loop learning** — `lead_feedback` biases future MQL scores per segment.
- **Contact identification** — Per-company contact discovery workflow.
- **Outreach** — Email draft generation, send/schedule, open tracking (pixel), engagement API.
- **Company crawler** — Crawl URLs, embeddings (pgvector), semantic search for RAG-style context in emails.
- **Settings** — CRM keys, ethical/notification toggles, LinkedIn API key field (integration depth varies).
- **Background jobs** — Not used currently; scheduled email was previously handled by Celery (*can be re-added later if needed*).

---

## 2. System Architecture

### 2.1 High-Level Explanation

1. **SPA (React + Vite)** talks to **FastAPI** over HTTP (`VITE_API_URL` or default `http://localhost:8000`).
2. **FastAPI** orchestrates **LangGraph/LangChain agents**, calls **Serper** (search), **Ollama** (local LLM), optional **ValidKit** (email validation), and persists to **PostgreSQL**.
3. **pgvector** (when enabled) stores document embeddings for crawler-powered context in outreach.

### 2.2 Architecture Diagram (Mermaid)

```mermaid
flowchart TB
  subgraph Client
    UI[React SPA\nVite + TanStack Query]
  end

  subgraph API
    FAST[FastAPI\nCORS enabled]
  end

  subgraph Data
    PG[(PostgreSQL\n+ pgvector)]
  end

  subgraph External
    SER[Serper API]
    OLL[Ollama LLM]
    VK[ValidKit API\noptional]
    CRM[HubSpot / Pipedrive\noptional]
    SMTP[SMTP\noptional]
  end

  UI -->|REST JSON| FAST
  FAST --> PG
  FAST --> SER
  FAST --> OLL
  FAST --> VK
  FAST --> CRM
  FAST --> SMTP
```

### 2.3 Component / Layer Architecture

```mermaid
flowchart LR
  subgraph Frontend
    P[Pages\nDashboard, Discover, Pipeline, Outreach]
    C[Components\nCards, Forms, Charts]
    A[API Client\naxios + TanStack Query]
    P --> C
    C --> A
  end

  subgraph Backend
    R[Routers\n/leads, /outreach, /crawler, /settings]
    S[Services\nSerper, Ollama, CRM, Email, Crawler]
    AG[Agents\nLangGraph workflows]
    R --> S
    R --> AG
    S --> AG
  end

  subgraph Data
    DB[(PostgreSQL)]
    VEC[(pgvector)]
  end

  A -->|HTTP| R
  R --> DB
  S --> DB
  S --> VEC
  AG --> S
```

### 2.4 Request Flow (End-to-End)

```mermaid
sequenceDiagram
  participant U as User / Browser
  participant UI as React SPA
  participant API as FastAPI
  participant SVC as Services / Agents
  participant EXT as Serper / Ollama / CRM
  participant DB as PostgreSQL

  U->>UI: Action (e.g. Discover leads)
  UI->>API: POST /api/leads/discover
  API->>DB: Load feedback profile
  API->>SVC: Run LangGraph workflow
  SVC->>EXT: Search / LLM calls
  EXT-->>SVC: Results
  SVC-->>API: Discovered + qualified leads
  API->>DB: Persist companies + intelligence
  API-->>UI: 200 + LeadIntelligence[]
  UI-->>U: Render cards / pipeline
```

### 2.5 Design Decisions

| Decision | Rationale |
|----------|-----------|
| **Ollama (local LLM)** | Reduces dependency on paid LLM APIs; configurable model (`qwen2.5:14b` default). |
| **Serper for discovery** | Structured web/company search API suitable for agent-driven discovery. |
| **PostgreSQL + SQLAlchemy** | Relational model for companies, leads, intelligence, outreach, settings; migrations via raw `ALTER` on startup for additive columns. |
| **Email “log” mode default** | Safe development: no accidental sends until `EMAIL_SENDER_MODE=smtp` + SMTP configured. |
| **CORS `allow_origins=["*"]`** | Simplifies local dev; *tighten for production*. |
| **Monorepo** | Single repo: `src/` frontend, `backend/app/` API. |

---

## 3. Project Structure

### 3.1 Top-Level Layout

```
AI-Lead/
├── src/                    # Frontend (React + TypeScript)
│   ├── api/                # Axios/fetch clients per domain
│   ├── components/         # UI (layout, leads, outreach, dashboard, shadcn)
│   ├── pages/              # Route-level screens
│   ├── hooks/, lib/, types/
│   └── App.tsx             # Routes
├── backend/
│   ├── app/
│   │   ├── main.py         # FastAPI app, routers, CORS, migrations hook
│   │   ├── config.py       # Env-based settings (Pydantic)
│   │   ├── agents/         # LangGraph workflows, discovery/qualification/outreach agents
│   │   ├── models/         # SQLAlchemy ORM
│   │   ├── routers/        # HTTP routes (leads, outreach, crawler, settings)
│   │   ├── schemas/        # Pydantic request/response models
│   │   ├── services/       # Serper, Ollama, email, CRM, RAG, crawler, etc.
│   │   └── utils/          # DB session, domain helpers, contacts
│   ├── requirements.txt
│   └── Dockerfile
├── docker-compose.yml      # db, backend, frontend
├── frontend.Dockerfile
└── docs/                   # This documentation
```

### 3.2 Module Responsibilities

| Area | Responsibility |
|------|----------------|
| `app/agents/` | Multi-step AI workflows (discovery → qualification, outreach copy). |
| `app/routers/leads.py` | Discovery, recent leads, intelligence PATCH, qualify, contacts, legacy outreach, stats, feedback profile, industry research. |
| `app/routers/outreach/` | Email generate/send/schedule/track; company-fit; automation (follow-up, sentiment, CRM export, nurture). |
| `app/routers/crawler.py` | Crawl, vector search, list/delete crawled companies, discover links. |
| `app/routers/settings.py` | User settings CRUD + CRM verify/disconnect. |
| `src/pages/*` | One main user journey per page (Dashboard, Discover, Pipeline, Detail, Outreach, Crawler, Settings). |

---

## 4. Data / Application Flow

### 4.1 Lead Discovery (Happy Path)

1. User sets filters on **Lead Discovery** → `POST /api/leads/discover` with `LeadDiscoveryRequest`.
2. API loads **feedback profile** for segment (industry/size) from DB.
3. **LangGraph workflow** runs: Serper + agents → discovered companies + qualified intel (signals, MQL, angles, pain points, etc.).
4. API **persists** `companies` + `company_intelligence`; returns list of `LeadIntelligence` to UI.
5. User sees cards; can open **Lead Detail**, run **qualify** / **identify contacts**, or move to **Outreach**.

**Lead discovery flowchart:**

```mermaid
flowchart TD
  A[User: Set filters] --> B[POST /api/leads/discover]
  B --> C[Load feedback profile from DB]
  C --> D[Run LangGraph workflow]
  D --> E[Serper: company search]
  E --> F[Agents: qualify + signals + MQL]
  F --> G[Persist companies + company_intelligence]
  G --> H[Return LeadIntelligence[]]
  H --> I[UI: render cards / pipeline]
```

### 4.2 Personalized Email Generation & Send

1. User (optionally) runs **Company Crawler** so `company_data` rows exist with embeddings.
2. `POST /api/outreach/generate` — Loads recent crawled docs, optional company-fit analysis, generates **EmailDraft**.
3. User approves → `POST /api/outreach/send` or `POST /api/outreach/schedule` — Creates `outreach_emails` with **tracking_token**; body may include tracking pixel URL.
4. Recipient opens email → mail client requests `GET /api/outreach/track/{token}` → GIF response + DB update (`opened`, `opened_at`).
5. `GET /api/outreach/engagement/{email_id}` for UI metrics.

**Outreach flow flowchart:**

```mermaid
flowchart TD
  subgraph Generate
    G1[POST /api/outreach/generate] --> G2[Load company_data / RAG]
    G2 --> G3[Company-fit analysis]
    G3 --> G4[Generate draft via Ollama]
    G4 --> G5[Return EmailDraft to UI]
  end

  subgraph SendOrSchedule
    S1[User approves] --> S2{Send or Schedule?}
    S2 -->|Send| S3[POST /api/outreach/send]
    S2 -->|Schedule| S4[POST /api/outreach/schedule]
    S3 --> S5[Create outreach_emails + tracking_token]
    S4 --> S5
    S5 --> S6[Inject tracking pixel in body]
    S6 --> S7[SMTP send or Celery for scheduled]
  end

  subgraph Track
    T1[Recipient opens email] --> T2[GET /api/outreach/track/token]
    T2 --> T3[Update opened_at + status]
    T3 --> T4[Return 1x1 GIF]
  end

  G5 --> S1
  S7 --> T1
```

### 4.3 CRM Export (Optional)

1. User configures CRM in **Settings** → `POST /api/settings` + `POST /api/settings/crm/verify`.
2. Automation or lead validation flows call CRM client (HubSpot/Pipedrive) or **log-only** mode when disconnected.

**CRM & settings flow:**

```mermaid
flowchart LR
  A[Settings page] --> B[POST /api/settings]
  B --> C[Save CRM type + API key]
  C --> D[POST /api/settings/crm/verify]
  D --> E{Connected?}
  E -->|Yes| F[CRM client: HubSpot / Pipedrive]
  E -->|No| G[Log-only client]
  F --> H[Export on validate / automation]
  G --> H
```

---

## 5. Components Breakdown

### 5.1 Frontend (Major)

| Page / area | Role |
|-------------|------|
| `Dashboard` | Stats, charts, weekly activity. |
| `LeadDiscovery` | Filters, discovery run, results. |
| `LeadPipeline` | List/filter persisted leads. |
| `LeadDetail` | Single company intelligence, actions. |
| `Outreach` | Email generator, send/schedule, MQL gauge. |
| `CompanyCrawler` | Trigger crawl, search embedded content. |
| `Settings` | Integrations and toggles. |
| `components/ui/*` | shadcn/Radix primitives. |
| `api/client.ts`, `api/leads.ts`, etc. | Typed API calls to FastAPI. |

### 5.2 Backend Services (Representative)

| Service | Role |
|---------|------|
| `serper_service` | Search for company discovery. |
| `ollama_service` | LLM calls. |
| `outreach_agent` / `outreach_service` | Copy generation, CRM payload building, context from crawled data. |
| `crawler_service` | Fetch & extract site text; embeddings. |
| `vector_store` / `embedding_service` / `rag_service` | Embeddings and retrieval. |
| `email_service` | Log vs SMTP send. |
| `crm_service` | HubSpot/Pipedrive vs log. |
| `feedback_service` | Feedback bias and profiles. |
| `email_validation_service` | ValidKit when key present. |
| `news_service` | Supplementary context where used. |

### 5.3 Database Design (Conceptual)

- **companies** — Core firmographics; 1:N **leads**, 1:1 **company_intelligence**.
- **leads** — Contacts; 1:N **outreach_emails**.
- **company_data** — Crawled pages + vectors for semantic search.
- **user_settings** — Single-row style app settings (CRM, flags).
- **lead_feedback** — Events for learning.
- **discovery_jobs** — Schema exists for async discovery jobs; *not wired to HTTP in current `leads` router (reserved for future Celery-based discovery)*.

---

## 6. API Documentation

**Interactive docs:** `GET http://<host>:8000/docs` (Swagger UI).

**Base paths:**

| Prefix | Tag |
|--------|-----|
| `/api/leads` | Leads |
| `/api/outreach` | Outreach (email, fit, automation) |
| `/api/crawler` | Crawler |
| `/api/settings` | Settings |

### 6.1 Leads (`/api/leads`)

| Method | Path | Description |
|--------|------|-------------|
| POST | `/discover` | Run AI discovery; body: industry/geography/size/limit/intent, etc. |
| GET | `/recent?limit=20` | Recent companies + intelligence. |
| PATCH | `/{lead_id}/intelligence` | Update intelligence fields (e.g. status, priority). |
| POST | `/qualify/{lead_id}` | Re-run qualification for lead. |
| POST | `/identify-contacts/{company_id}` | Identify contacts for company. |
| POST | `/outreach` | Legacy outreach generation tied to lead_id. |
| GET | `/companies` | List companies. |
| GET | `/leads` | List leads. |
| GET | `/stats` | Aggregate stats. |
| GET | `/feedback-profile` | Feedback-derived profile for segment. |
| GET | `/industry-research/{industry}` | Research snippet for industry. |

**Example — Discover request (abbreviated):**

```json
POST /api/leads/discover
{
  "industry": "BFSI",
  "geography": "United States",
  "size": "Mid-Market",
  "limit": 10,
  "intent_signal": "Any",
  "strict_sources_only": true
}
```

**Example — Discover success:** `200` → JSON array of `LeadIntelligence` (company name, website, MQL, signals, decision_makers, …).  
**Example — failure:** `400` if no companies discovered.

### 6.2 Outreach (`/api/outreach`)

| Method | Path | Description |
|--------|------|-------------|
| POST | `/generate` | Generate email draft from lead/company context. |
| POST | `/send` | Persist + send (or log) email with tracking. |
| POST | `/schedule` | Schedule email for later Celery send. |
| GET | `/track/{token}` | Tracking pixel (returns GIF). |
| GET | `/engagement/{email_id}` | Open/click stats. |
| POST | `/company-fit` | Analyze fit between lead and “our” company. |
| POST | `/decision-makers` | Decision-maker analysis. |
| POST | `/follow-up-strategy` | Suggested follow-ups. |
| POST | `/reply-sentiment` | Classify reply sentiment. |
| POST | `/export-crm` | Export to CRM. |
| POST | `/nurture-sequence` | Nurture sequence suggestions. |

*Exact JSON bodies match Pydantic models in `app/schemas/` — use `/docs` for full schemas.*

### 6.3 Crawler (`/api/crawler`)

| Method | Path | Description |
|--------|------|-------------|
| POST | `/crawl` | Crawl URL(s). |
| POST | `/search` | Semantic search over embeddings. |
| GET | `/companies` | List crawled companies. |
| POST | `/discover` | Discover links from seed. |
| DELETE | `/companies/{company_id}` | Remove crawled entry. |

### 6.4 Settings (`/api/settings`)

| Method | Path | Description |
|--------|------|-------------|
| GET | `` | Get `user_settings`. |
| POST | `` | Upsert settings. |
| POST | `/crm/verify` | Verify CRM connection. |
| POST | `/crm/disconnect` | Disconnect CRM. |

### 6.5 Authentication

- **There is no JWT/session auth on API routes in the current codebase.**  
- *Assumption for production: add API keys, OAuth2, or network-level restrictions (VPN, private ingress).*

---

## 7. Database Schema

### 7.1 Tables (ORM)

| Table | Purpose | Key fields |
|-------|---------|------------|
| **companies** | Account | `name`, `industry`, `geography`, `size`, `website`, `description` |
| **leads** | Contact | `company_id`, `name`, `title`, `email` (unique), `mql_score`, `status`, `qualification_signals` |
| **outreach_emails** | Email record | `lead_id`, `subject`, `body`, `status`, `tracking_token`, `opened_at`, `click_count`, `scheduled_at`, `sent_at` |
| **company_intelligence** | AI layer | `company_id` (unique), `priority`, `status`, `mql_score`, `signals_json`, `decision_makers_json`, `industry_insight`, `pain_points_json`, … |
| **company_data** | Crawl + RAG | `company_url` (unique), `content`, `embedding` (384-d), `crawl_status` |
| **user_settings** | App config | CRM fields, booleans for ethics/notifications |
| **lead_feedback** | Learning | `company_id`, `event_type`, `context`, `signal_types_json`, `mql_score` |
| **discovery_jobs** | Async jobs | `status`, `request_json`, `result_json`, `error` |

### 7.2 Relationships

```mermaid
erDiagram
  companies ||--o{ leads : has
  companies ||--o| company_intelligence : has
  companies ||--o{ lead_feedback : has
  leads ||--o{ outreach_emails : has
```

---

## 8. Authentication & Authorization

| Topic | Current state | Recommendation |
|-------|----------------|----------------|
| User login | *Not implemented in API* | Add IdP (e.g. Auth0, Cognito) or internal SSO. |
| API keys | *None* | Gateway or FastAPI dependencies for service accounts. |
| CRM | API keys stored in `user_settings` | Encrypt at rest; rotate keys; least-privilege CRM scopes. |
| Admin vs user | *Single tenant implied* | RBAC if multi-team. |

---

## 9. Third-Party Integrations

| Service | Usage |
|---------|--------|
| **Serper** | Web/company search (`SERPER_API_KEY` — required). |
| **Ollama** | LLM inference (`OLLAMA_BASE_URL`, model e.g. `qwen2.5:14b`). |
| **ValidKit** | Optional email validation (`VALIDKIT_API_KEY`). |
| **HubSpot / Pipedrive** | CRM upsert when connected. |
| **SMTP** | Real email when `EMAIL_SENDER_MODE=smtp` + SMTP env vars (*extend `config.py` as needed for full SMTP settings*). |
| **LinkedIn** | Field in settings; *full automation depends on LinkedIn API compliance and implementation depth*. |

---

## 10. Deployment Architecture

### 10.1 Hosting (*typical; not fully codified in repo*)

| Tier | Suggested |
|------|-----------|
| Frontend | Static hosting (S3+CloudFront, Vercel, Netlify) or container behind CDN. |
| Backend | Container (ECS, Cloud Run, K8s, VM) with health checks on `/`. |
| DB | Managed PostgreSQL with **pgvector** extension enabled. |
| Ollama | GPU node or separate LLM service reachable from backend. |

### 10.2 Docker Compose (as in repo)

- **db:** PostgreSQL 16, DB `ai_leads`.
- **backend:** Uvicorn on 8000.
- **frontend:** Vite dev server on 5173.

> **Note:** Compose `DATABASE_URL` examples may use `localhost` from inside containers — *adjust to `db` hostname for container-to-container networking.*

### 10.3 CI/CD

- *No GitHub Actions / GitLab CI found in scope — define pipelines for: lint, `pytest`, `npm test`, `vite build`, image build/push, migrations.*

### 10.4 Environments

| Env | Purpose |
|-----|---------|
| **dev** | Local Vite + Uvicorn, log email, open CORS. |
| **staging** | Parity with prod, test CRM sandbox. |
| **prod** | Locked CORS, SMTP, secrets manager, monitored LLM/search quotas. |

---

## 11. Error Handling & Logging

| Layer | Behavior |
|-------|----------|
| API | FastAPI `HTTPException` (4xx/5xx); some routes wrap exceptions as 500 with `detail=str(e)`. |
| Logging | Predominantly **`print()`** statements (discover, CRM, email, tracking). |
| Celery | Print on task failure + DB rollback on scheduled send errors. |

**Gaps / improvements:** Structured logging (JSON), correlation IDs, centralized log aggregation (e.g. CloudWatch, Datadog), and avoiding raw exception strings in client responses.

---

## 12. Performance Considerations

- **Discovery** — LLM + search latency dominates; consider async jobs (`discovery_jobs` + Celery) for large limits.
- **DB** — Indexes on `companies.name`, `leads.email`, `company_data.company_url`, `outreach_emails.tracking_token`.
- **Vector search** — pgvector indexes for similarity search at scale.
- **Caching** — *Not central today;* cache Serper/industry research where safe.
- **Frontend** — TanStack Query for request caching/deduping.

---

## 13. Security Considerations

| Area | Notes |
|------|--------|
| **Secrets** | `.env` for keys; never commit. Docker Compose should not embed real passwords in committed files. |
| **CORS** | Wildcard in dev; restrict in prod. |
| **Tracking pixel** | Privacy/regional rules (GDPR) may require consent for open tracking. |
| **PII** | Emails and contacts in DB — encryption at rest, access control, retention policy. |
| **Injection** | Use parameterized queries (SQLAlchemy); validate inputs via Pydantic. |

---

## 14. Scalability Plan

| Bottleneck | Direction |
|------------|-----------|
| LLM throughput | Horizontal API replicas; queue long discovery to Celery; rate-limit per tenant. |
| Ollama | Dedicated GPU pool or switch to hosted LLM with autoscaling. |
| DB | Read replicas for reporting; partition high-volume tables if needed. |
| Celery | Multiple workers; separate queues for email vs discovery. |

---

## 15. Future Improvements

1. **Wire `discovery_jobs`** to Celery for non-blocking discovery + progress polling.
2. **Celery Beat** in `docker-compose` for reliable scheduled email sending.
3. **AuthN/Z** — OAuth2 + org/role model.
4. **Structured logging + metrics** — OpenTelemetry, Prometheus.
5. **Alembic** — Replace ad-hoc `ALTER` migrations with versioned migrations.
6. **Fix outreach engagement → intelligence join** — Tracking uses `lead_id`; intelligence is keyed by `company_id` (*verify business logic alignment*).
7. **Scheduled email recipient** — Task currently uses placeholder recipient; extend model to store contact email for Celery sends.
8. **E2E tests** — Playwright against staging API.
9. **Rate limiting** — Per-IP or per-key on expensive endpoints.

---

## Document Control

| Item | Value |
|------|--------|
| **Project name** | AI Lead (AI Lead Mining & Outreach) |
| **API title** | AI Lead Mining & Outreach API v1.0.0 |
| **Last aligned to codebase** | March 2025 (repository snapshot) |

For setup steps, see `backend/README.md`, `backend/CRAWLER_SETUP.md`, and root `docker-compose.yml`.
