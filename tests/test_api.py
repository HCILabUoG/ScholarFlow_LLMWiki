from collections.abc import Iterator

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

import llm_wiki.models  # noqa: F401
from llm_wiki.api.deps import get_saas_client_dep
from llm_wiki.db.base import Base
from llm_wiki.db.session import get_db
from llm_wiki.integrations.saas_client import MockSaaSClient
from llm_wiki.main import app


def make_client() -> TestClient:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    TestingSessionLocal = sessionmaker(autoflush=False, bind=engine, expire_on_commit=False)

    def override_get_db() -> Iterator[Session]:
        with TestingSessionLocal() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_saas_client_dep] = lambda: MockSaaSClient()
    return TestClient(app)


def test_service_token_authorization() -> None:
    client = make_client()

    response = client.post("/api/v1/sync/knowledge-bases/kb_001")

    assert response.status_code == 401


def test_api_happy_path_paper_to_wiki_and_publish_guard() -> None:
    client = make_client()
    headers = {"X-Service-Token": "local-dev-token"}

    assert client.post("/api/v1/sync/knowledge-bases/kb_001", headers=headers).status_code == 200
    assert client.post("/api/v1/sync/knowledge-bases/kb_001/workspaces", headers=headers).status_code == 200
    paper = client.post(
        "/api/v1/papers",
        headers=headers,
        json={
            "kb_id": "kb_001",
            "title": "Method Study for Retrieval Augmented Generation",
            "abstract": "This study uses a method and survey participants.",
            "year": 2025
        },
    ).json()
    process = client.post(f"/api/v1/papers/{paper['id']}/process", headers=headers).json()
    draft = client.post(
        f"/api/v1/papers/{paper['id']}/generate-wiki-draft",
        headers=headers,
        params={"external_workspace_id": process["external_workspace_ids"][0], "page_type": "study"},
    ).json()

    publish_blocked = client.post(f"/api/v1/wiki-pages/{draft['id']}/publish", headers=headers)
    reviewed = client.post(f"/api/v1/wiki-pages/{draft['id']}/sync-review", headers=headers)
    published = client.post(f"/api/v1/wiki-pages/{draft['id']}/publish", headers=headers)
    search = client.get(
        "/api/v1/knowledge-bases/kb_001/wiki-pages/search",
        headers=headers,
        params={"q": "retrieval"},
    )

    assert publish_blocked.status_code == 409
    assert reviewed.json()["status"] == "reviewed"
    assert published.json()["status"] == "published"
    assert len(search.json()) == 1


def test_api_invalid_knowledge_base_sync() -> None:
    client = make_client()

    response = client.post(
        "/api/v1/sync/knowledge-bases/missing",
        headers={"X-Service-Token": "local-dev-token"},
    )

    assert response.status_code == 404
