# LLM Wiki Knowledge Base Module

Backend and CLI foundation for the ScholarFlow LLM Wiki knowledge base service.

This module is intentionally UI-free. It syncs knowledge base and workspace context from the
existing SaaS API, processes public academic papers, generates traceable wiki drafts, accepts
review/publish decisions from the SaaS, and exposes published wiki retrieval through internal APIs
and CLI commands.

## Local Quick Start

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/alembic upgrade head
.venv/bin/llm-wiki kb sync --kb-id kb_001
.venv/bin/llm-wiki workspace sync --kb-id kb_001
.venv/bin/llm-wiki paper register --kb-id kb_001 --title "LLM Research Workflows" --abstract "This study proposes a method for literature review automation." --year 2025
```

Without `SAAS_API_BASE_URL`, the module uses `llm_wiki/data/mock_saas.json` for local development.

## Service API

Run the internal API:

```bash
.venv/bin/uvicorn llm_wiki.main:app --reload
```

All internal API calls require a service token. In local development the default token is
`local-dev-token`; send it as `X-Service-Token`, `X-API-Key`, or a bearer token.

## Environment

See `.env.example` for supported configuration, including SaaS API credentials and database URL.
