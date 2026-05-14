from __future__ import annotations

import json
import time
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

import httpx
from pydantic import ValidationError

from llm_wiki.core.config import Settings, settings
from llm_wiki.schemas.saas import (
    SaaSKnowledgeBase,
    SaaSPaperMetadata,
    SaaSProject,
    SaaSPublishDecision,
    SaaSReviewDecision,
    SaaSWorkspace,
)


class SaaSClientError(RuntimeError):
    pass


class SaaSNotFoundError(SaaSClientError):
    pass


class SaaSClient(ABC):
    @abstractmethod
    def get_knowledge_base(self, kb_id: str) -> SaaSKnowledgeBase:
        raise NotImplementedError

    @abstractmethod
    def list_knowledge_bases(self, filters: dict[str, Any] | None = None) -> list[SaaSKnowledgeBase]:
        raise NotImplementedError

    @abstractmethod
    def get_workspace(self, workspace_id: str) -> SaaSWorkspace:
        raise NotImplementedError

    @abstractmethod
    def list_workspaces(self, kb_id: str) -> list[SaaSWorkspace]:
        raise NotImplementedError

    @abstractmethod
    def get_project(self, project_id: str) -> SaaSProject:
        raise NotImplementedError

    @abstractmethod
    def list_projects(self, filters: dict[str, Any] | None = None) -> list[SaaSProject]:
        raise NotImplementedError

    @abstractmethod
    def get_paper_metadata(self, paper_id: str) -> SaaSPaperMetadata:
        raise NotImplementedError

    @abstractmethod
    def push_paper_processing_status(
        self,
        paper_id: str,
        status: str,
        details: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def push_workspace_classification_suggestions(
        self,
        paper_id: str,
        suggestions: list[dict[str, Any]],
    ) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def push_wiki_draft(self, kb_id: str, workspace_id: str, draft: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def update_wiki_page_status(self, wiki_page_id: str, status: str) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def get_review_decision(self, wiki_page_id: str) -> SaaSReviewDecision:
        raise NotImplementedError

    @abstractmethod
    def get_publish_decision(self, wiki_page_id: str) -> SaaSPublishDecision:
        raise NotImplementedError


def _normalize_kb(payload: dict[str, Any]) -> dict[str, Any]:
    normalized = dict(payload)
    normalized["id"] = str(normalized.get("id") or normalized.get("external_kb_id"))
    normalized["title"] = normalized.get("title") or normalized.get("name") or normalized["id"]
    if "research_scope" not in normalized:
        normalized["research_scope"] = {
            "notes": normalized.get("research_domain") or normalized.get("description") or ""
        }
    return normalized


def _normalize_workspace(payload: dict[str, Any], kb_id: str | None = None) -> dict[str, Any]:
    normalized = dict(payload)
    normalized["id"] = str(normalized.get("id") or normalized.get("external_workspace_id"))
    normalized["knowledge_base_id"] = str(
        normalized.get("knowledge_base_id")
        or normalized.get("external_kb_id")
        or normalized.get("kb_id")
        or kb_id
    )
    normalized["title"] = normalized.get("title") or normalized.get("name") or normalized["id"]
    normalized["type"] = normalized.get("type") or normalized.get("workspace_type") or "custom"
    return normalized


def _normalize_project(payload: dict[str, Any]) -> dict[str, Any]:
    normalized = dict(payload)
    normalized["id"] = str(normalized.get("id") or normalized.get("external_project_id"))
    normalized["title"] = normalized.get("title") or normalized.get("name") or normalized["id"]
    return normalized


def _normalize_paper(payload: dict[str, Any]) -> dict[str, Any]:
    normalized = dict(payload)
    normalized["id"] = str(normalized.get("id") or normalized.get("external_paper_id"))
    normalized["knowledge_base_id"] = normalized.get("knowledge_base_id") or normalized.get(
        "external_kb_id"
    )
    normalized["source_type"] = normalized.get("source_type") or "saas"
    return normalized


class HttpSaaSClient(SaaSClient):
    def __init__(self, config: Settings = settings) -> None:
        if not config.saas_api_base_url:
            raise SaaSClientError("SAAS_API_BASE_URL is required for the HTTP SaaS client")
        self.config = config
        self.base_url = config.saas_api_base_url.rstrip("/")
        self.headers = {"Accept": "application/json"}
        if config.saas_token:
            self.headers["Authorization"] = f"Bearer {config.saas_token}"
            self.headers["X-API-Key"] = config.saas_token

    def _request(
        self,
        method: str,
        path: str,
        *,
        json_payload: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> Any:
        url = f"{self.base_url}{path}"
        last_error: Exception | None = None
        for attempt in range(self.config.saas_retry_count + 1):
            try:
                with httpx.Client(timeout=self.config.saas_timeout_seconds) as client:
                    response = client.request(
                        method,
                        url,
                        headers=self.headers,
                        json=json_payload,
                        params=params,
                    )
                if response.status_code == 404:
                    raise SaaSNotFoundError(f"SaaS resource not found: {path}")
                response.raise_for_status()
                if not response.content:
                    return {}
                return response.json()
            except SaaSNotFoundError:
                raise
            except (httpx.HTTPError, json.JSONDecodeError) as exc:
                last_error = exc
                if attempt < self.config.saas_retry_count:
                    time.sleep(min(0.2 * (attempt + 1), 1.0))
                    continue
                raise SaaSClientError(f"SaaS API request failed: {method} {path}") from exc
        raise SaaSClientError(f"SaaS API request failed: {method} {path}") from last_error

    def get_knowledge_base(self, kb_id: str) -> SaaSKnowledgeBase:
        return SaaSKnowledgeBase.model_validate(_normalize_kb(self._request("GET", f"/knowledge-bases/{kb_id}")))

    def list_knowledge_bases(self, filters: dict[str, Any] | None = None) -> list[SaaSKnowledgeBase]:
        payload = self._request("GET", "/knowledge-bases", params=filters)
        items = payload.get("items", payload) if isinstance(payload, dict) else payload
        return [SaaSKnowledgeBase.model_validate(_normalize_kb(item)) for item in items]

    def get_workspace(self, workspace_id: str) -> SaaSWorkspace:
        return SaaSWorkspace.model_validate(
            _normalize_workspace(self._request("GET", f"/workspaces/{workspace_id}"))
        )

    def list_workspaces(self, kb_id: str) -> list[SaaSWorkspace]:
        payload = self._request("GET", f"/knowledge-bases/{kb_id}/workspaces")
        items = payload.get("items", payload) if isinstance(payload, dict) else payload
        return [SaaSWorkspace.model_validate(_normalize_workspace(item, kb_id)) for item in items]

    def get_project(self, project_id: str) -> SaaSProject:
        return SaaSProject.model_validate(_normalize_project(self._request("GET", f"/projects/{project_id}")))

    def list_projects(self, filters: dict[str, Any] | None = None) -> list[SaaSProject]:
        payload = self._request("GET", "/projects", params=filters)
        items = payload.get("items", payload) if isinstance(payload, dict) else payload
        return [SaaSProject.model_validate(_normalize_project(item)) for item in items]

    def get_paper_metadata(self, paper_id: str) -> SaaSPaperMetadata:
        return SaaSPaperMetadata.model_validate(
            _normalize_paper(self._request("GET", f"/papers/{paper_id}"))
        )

    def push_paper_processing_status(
        self,
        paper_id: str,
        status: str,
        details: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return dict(
            self._request(
                "POST",
                f"/papers/{paper_id}/processing-status",
                json_payload={"status": status, "details": details or {}},
            )
        )

    def push_workspace_classification_suggestions(
        self,
        paper_id: str,
        suggestions: list[dict[str, Any]],
    ) -> dict[str, Any]:
        return dict(
            self._request(
                "POST",
                f"/papers/{paper_id}/workspace-suggestions",
                json_payload={"suggestions": suggestions},
            )
        )

    def push_wiki_draft(self, kb_id: str, workspace_id: str, draft: dict[str, Any]) -> dict[str, Any]:
        return dict(
            self._request(
                "POST",
                f"/knowledge-bases/{kb_id}/workspaces/{workspace_id}/wiki-drafts",
                json_payload=draft,
            )
        )

    def update_wiki_page_status(self, wiki_page_id: str, status: str) -> dict[str, Any]:
        return dict(
            self._request(
                "PATCH",
                f"/wiki-pages/{wiki_page_id}/status",
                json_payload={"status": status},
            )
        )

    def get_review_decision(self, wiki_page_id: str) -> SaaSReviewDecision:
        return SaaSReviewDecision.model_validate(
            self._request("GET", f"/wiki-pages/{wiki_page_id}/review-decision")
        )

    def get_publish_decision(self, wiki_page_id: str) -> SaaSPublishDecision:
        return SaaSPublishDecision.model_validate(
            self._request("GET", f"/wiki-pages/{wiki_page_id}/publish-decision")
        )


class MockSaaSClient(SaaSClient):
    def __init__(self, fixture_path: str | Path | None = None) -> None:
        path = Path(fixture_path or settings.saas_mock_fixture_path)
        if not path.is_absolute():
            path = Path.cwd() / path
        if not path.exists():
            path = settings.saas_mock_fixture_path
        self.fixture_path = path
        self.data = json.loads(path.read_text(encoding="utf-8"))
        self.pushed_drafts: dict[str, dict[str, Any]] = {}

    def _lookup(self, collection: str, item_id: str) -> dict[str, Any]:
        for item in self.data.get(collection, []):
            if str(item.get("id")) == str(item_id):
                return dict(item)
        raise SaaSNotFoundError(f"Mock SaaS {collection} resource not found: {item_id}")

    def get_knowledge_base(self, kb_id: str) -> SaaSKnowledgeBase:
        try:
            return SaaSKnowledgeBase.model_validate(_normalize_kb(self._lookup("knowledge_bases", kb_id)))
        except ValidationError as exc:
            raise SaaSClientError(f"Invalid mock knowledge base fixture: {kb_id}") from exc

    def list_knowledge_bases(self, filters: dict[str, Any] | None = None) -> list[SaaSKnowledgeBase]:
        del filters
        return [
            SaaSKnowledgeBase.model_validate(_normalize_kb(item))
            for item in self.data.get("knowledge_bases", [])
        ]

    def get_workspace(self, workspace_id: str) -> SaaSWorkspace:
        return SaaSWorkspace.model_validate(_normalize_workspace(self._lookup("workspaces", workspace_id)))

    def list_workspaces(self, kb_id: str) -> list[SaaSWorkspace]:
        return [
            SaaSWorkspace.model_validate(_normalize_workspace(item, kb_id))
            for item in self.data.get("workspaces", [])
            if str(item.get("knowledge_base_id") or item.get("external_kb_id")) == str(kb_id)
        ]

    def get_project(self, project_id: str) -> SaaSProject:
        return SaaSProject.model_validate(_normalize_project(self._lookup("projects", project_id)))

    def list_projects(self, filters: dict[str, Any] | None = None) -> list[SaaSProject]:
        del filters
        return [SaaSProject.model_validate(_normalize_project(item)) for item in self.data.get("projects", [])]

    def get_paper_metadata(self, paper_id: str) -> SaaSPaperMetadata:
        return SaaSPaperMetadata.model_validate(_normalize_paper(self._lookup("papers", paper_id)))

    def push_paper_processing_status(
        self,
        paper_id: str,
        status: str,
        details: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return {"paper_id": paper_id, "status": status, "details": details or {}, "accepted": True}

    def push_workspace_classification_suggestions(
        self,
        paper_id: str,
        suggestions: list[dict[str, Any]],
    ) -> dict[str, Any]:
        return {"paper_id": paper_id, "suggestions": suggestions, "accepted": True}

    def push_wiki_draft(self, kb_id: str, workspace_id: str, draft: dict[str, Any]) -> dict[str, Any]:
        external_id = draft.get("external_wiki_page_id") or f"saas_{draft.get('id', len(self.pushed_drafts) + 1)}"
        payload = {
            "external_wiki_page_id": external_id,
            "kb_id": kb_id,
            "workspace_id": workspace_id,
            "draft": draft,
            "accepted": True,
        }
        self.pushed_drafts[external_id] = payload
        return payload

    def update_wiki_page_status(self, wiki_page_id: str, status: str) -> dict[str, Any]:
        return {"wiki_page_id": wiki_page_id, "status": status, "accepted": True}

    def get_review_decision(self, wiki_page_id: str) -> SaaSReviewDecision:
        decisions = self.data.get("review_decisions", {})
        payload = decisions.get(wiki_page_id) or decisions.get("default") or {}
        return SaaSReviewDecision.model_validate(
            {"wiki_page_id": wiki_page_id, **payload}
        )

    def get_publish_decision(self, wiki_page_id: str) -> SaaSPublishDecision:
        decisions = self.data.get("publish_decisions", {})
        payload = decisions.get(wiki_page_id) or decisions.get("default") or {}
        return SaaSPublishDecision.model_validate(
            {"wiki_page_id": wiki_page_id, **payload}
        )


def get_saas_client(config: Settings = settings) -> SaaSClient:
    if config.saas_api_base_url and not config.saas_use_mock:
        return HttpSaaSClient(config)
    return MockSaaSClient(config.saas_mock_fixture_path)
