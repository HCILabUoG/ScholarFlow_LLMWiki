from datetime import datetime
from typing import Any

from pydantic import Field, field_validator

from llm_wiki.models.enums import WorkspaceType
from llm_wiki.schemas.common import APIModel


class SaaSKnowledgeBase(APIModel):
    id: str
    owner_id: str | None = None
    organization_id: str | None = None
    title: str
    description: str | None = None
    research_scope: dict[str, Any] = Field(default_factory=dict)
    status: str = "active"
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @field_validator("research_scope", mode="before")
    @classmethod
    def coerce_research_scope(cls, value: Any) -> dict[str, Any]:
        if value is None:
            return {}
        if isinstance(value, str):
            return {"notes": value}
        return dict(value)


class SaaSWorkspace(APIModel):
    id: str
    knowledge_base_id: str
    owner_id: str | None = None
    organization_id: str | None = None
    type: WorkspaceType = WorkspaceType.CUSTOM
    title: str
    description: str | None = None
    status: str = "active"
    created_at: datetime | None = None
    updated_at: datetime | None = None


class SaaSProject(APIModel):
    id: str
    owner_id: str | None = None
    organization_id: str | None = None
    title: str
    target: str | None = None
    project_type: str | None = None
    linked_knowledge_bases: list[str] = Field(default_factory=list)
    selected_workspaces: list[str] = Field(default_factory=list)
    retrieval_scope: dict[str, Any] = Field(default_factory=dict)
    status: str = "active"
    created_at: datetime | None = None
    updated_at: datetime | None = None


class SaaSPaperMetadata(APIModel):
    id: str
    knowledge_base_id: str | None = None
    owner_id: str | None = None
    organization_id: str | None = None
    title: str
    authors: list[str] = Field(default_factory=list)
    year: int | None = None
    venue: str | None = None
    doi: str | None = None
    url: str | None = None
    abstract: str | None = None
    keywords: list[str] = Field(default_factory=list)
    source_type: str = "saas"
    source_uri: str | None = None
    raw_text: str | None = None


class SaaSReviewDecision(APIModel):
    wiki_page_id: str
    decision: str = "pending"
    status: str = "pending"
    approved: bool = False
    reviewer_id: str | None = None
    content: str | None = None
    summary: str | None = None
    title: str | None = None
    details: dict[str, Any] = Field(default_factory=dict)


class SaaSPublishDecision(APIModel):
    wiki_page_id: str
    decision: str = "pending"
    approved: bool = False
    publisher_id: str | None = None
    details: dict[str, Any] = Field(default_factory=dict)
