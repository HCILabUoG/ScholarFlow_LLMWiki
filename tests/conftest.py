import os
from collections.abc import Iterator

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

os.environ.setdefault("LLM_WIKI_SERVICE_TOKEN", "local-dev-token")
os.environ.setdefault("SAAS_USE_MOCK", "true")

import llm_wiki.models  # noqa: E402,F401
from llm_wiki.db.base import Base  # noqa: E402
from llm_wiki.integrations.saas_client import MockSaaSClient  # noqa: E402
from llm_wiki.schemas.paper import PaperCreate  # noqa: E402
from llm_wiki.services.knowledge_base_sync_service import KnowledgeBaseSyncService  # noqa: E402
from llm_wiki.services.paper_service import PaperService  # noqa: E402
from llm_wiki.services.workspace_sync_service import WorkspaceSyncService  # noqa: E402


@pytest.fixture()
def db_session() -> Iterator[Session]:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    TestingSessionLocal = sessionmaker(autoflush=False, bind=engine, expire_on_commit=False)
    with TestingSessionLocal() as db:
        yield db
    Base.metadata.drop_all(engine)


@pytest.fixture()
def saas_client() -> MockSaaSClient:
    return MockSaaSClient()


@pytest.fixture()
def synced_context(db_session: Session, saas_client: MockSaaSClient) -> None:
    KnowledgeBaseSyncService.sync_knowledge_base(db_session, "kb_001", saas_client)
    WorkspaceSyncService.sync_workspaces_for_knowledge_base(db_session, "kb_001", saas_client)


@pytest.fixture()
def registered_paper(db_session: Session, synced_context: None):
    return PaperService.register_paper(
        db_session,
        PaperCreate(
            kb_id="kb_001",
            title="A Framework and Method for LLM Literature Review Automation",
            abstract=(
                "This study proposes a framework and method for literature review automation. "
                "Survey participants reported improved retrieval. Limitations include a small sample. "
                "Future work should evaluate private RAG."
            ),
            year=2025,
            keywords=["LLM", "literature review", "method"],
            raw_text=(
                "Abstract\nThis study proposes a framework and method for literature review automation.\n"
                "Methods\nWe used survey analysis.\nFindings\nParticipants reported improved retrieval.\n"
                "Limitations\nThe sample was small.\nFuture Work\nFuture work should evaluate private RAG."
            ),
        ),
    )
