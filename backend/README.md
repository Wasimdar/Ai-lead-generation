# AI Leads Backend

FastAPI backend for AI-powered leads mining and auto outreach.

## Features

- Lead discovery by industry, geography, size
- Lead qualification with signal analysis
- Contact identification for decision-makers
- Personalized email generation and MQL scoring
- Multi-agent AI system using LangGraph and Ollama

## Setup

1. Create virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. Install dependencies:
   ```bash
   pip install -e .
   ```

3. Set environment variables:
   Copy the root `.env.example` to `backend/.env` (or create `.env` in project root for Docker) and set at least:
   ```
   SERPER_API_KEY=your_serper_api_key
   DATABASE_URL=postgresql://user:password@localhost:5432/ai_leads
   OLLAMA_BASE_URL=http://localhost:11434/api
   API_BASE_URL=http://localhost:8000
   ```
   Optional: `VALIDKIT_API_KEY`, `SERPER_BASE_URL`, `VALIDKIT_BASE_URL`, `QWEN_MODEL`. All URLs and keys are read from `.env` (no hardcoded URLs in code).

4. Run Ollama server with Qwen 14B model:
   ```bash
   ollama serve
   ollama pull qwen:14b
   ```

5. Run the application:
   ```bash
   uvicorn app.main:app --reload
   ```

## API Documentation

Once running, visit http://localhost:8000/docs for interactive API docs.