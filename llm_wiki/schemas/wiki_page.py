from datetime import datetime
from typing import Any

from llm_wiki.models.enums import WikiPageStatus, WikiPageType
from llm_wiki.schemas.common import APIModel, ReadModel


class WikiDraftCreate(APIModel):
    paper_id: str
    external_workspace_id: str
    page_type: WikiPageType = WikiPageType.GENERAL


class WikiPageUpdate(APIModel):
    title: str | None = None
    summary: str | None = None
    content: str | None = None
    status: WikiPageStatus | None = None
    page_type: WikiPageType | None = None
    source_paper_ids: list[str] | None = None


class WikiPageRead(ReadModel):
    external_wiki_page_id: str | None = None
    external_kb_id: str
    external_workspace_id: str
    owner_id: str | None = None
    organization_id: str | None = None
    page_type: WikiPageType
    title: str
    summary: str | None = None
    content: str
    source_paper_ids: list[str]
    status: WikiPageStatus
    version: int
    published_at: datetime | None = None
    last_synced_at: datetime | None = None


class WikiSearchResult(APIModel):
    results: list[WikiPageRead]
    query: str | None = None
    filters: dict[str, Any]
