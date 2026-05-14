from typing import Any

from pydantic import Field

from llm_wiki.schemas.common import APIModel


class PaperToWikiRequest(APIModel):
    external_kb_id: str = Field(alias="kb_id")
    paper_id: str
    push_draft: bool = True


class WorkflowState(APIModel):
    external_kb_id: str
    paper_id: str | None = None
    external_paper_id: str | None = None
    external_workspace_ids: list[str] = Field(default_factory=list)
    parsed_result: dict[str, Any] = Field(default_factory=dict)
    classification_result: dict[str, Any] = Field(default_factory=dict)
    extraction_result: dict[str, Any] = Field(default_factory=dict)
    wiki_page_id: str | None = None
    external_wiki_page_id: str | None = None
    review_status: str | None = None
    errors: list[str] = Field(default_factory=list)
