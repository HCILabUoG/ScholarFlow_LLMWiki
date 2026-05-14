from typing import Any
from uuid import UUID

from pydantic import Field

from llm_wiki.models.enums import AssignmentType, PaperStatus, SourceType
from llm_wiki.schemas.common import APIModel, ReadModel


class PaperCreate(APIModel):
    external_paper_id: str | None = None
    external_kb_id: str = Field(alias="kb_id")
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
    source_type: SourceType = SourceType.MANUAL
    source_uri: str | None = None
    raw_text: str | None = None


class PaperUpdate(APIModel):
    title: str | None = None
    authors: list[str] | None = None
    year: int | None = None
    venue: str | None = None
    doi: str | None = None
    url: str | None = None
    abstract: str | None = None
    keywords: list[str] | None = None
    source_type: SourceType | None = None
    source_uri: str | None = None
    raw_text: str | None = None
    parsed_sections: dict[str, Any] | None = None
    status: PaperStatus | None = None
    parse_quality_score: float | None = None


class PaperRead(ReadModel):
    external_paper_id: str | None = None
    external_kb_id: str
    owner_id: str | None = None
    organization_id: str | None = None
    title: str
    authors: list[str]
    year: int | None = None
    venue: str | None = None
    doi: str | None = None
    url: str | None = None
    abstract: str | None = None
    keywords: list[str]
    source_type: SourceType
    source_uri: str | None = None
    raw_text: str | None = None
    parsed_sections: dict[str, Any]
    status: PaperStatus
    parse_quality_score: float | None = None


class PaperWorkspaceAssignmentCreate(APIModel):
    paper_id: UUID
    external_workspace_id: str
    assignment_type: AssignmentType = AssignmentType.AGENT_SUGGESTED
    confidence: float = 0.0
    rationale: str | None = None
    assigned_by: str = "llm_wiki"


class PaperWorkspaceAssignmentRead(ReadModel):
    paper_id: UUID
    external_workspace_id: str
    assignment_type: AssignmentType
    confidence: float
    rationale: str | None = None
    assigned_by: str
