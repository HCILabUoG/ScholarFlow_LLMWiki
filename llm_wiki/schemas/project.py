from datetime import datetime
from typing import Any

from llm_wiki.schemas.common import ReadModel


class SyncedProjectRead(ReadModel):
    external_project_id: str
    owner_id: str | None = None
    organization_id: str | None = None
    title: str
    target: str | None = None
    project_type: str | None = None
    linked_knowledge_bases: list[str]
    selected_workspaces: list[str]
    retrieval_scope: dict[str, Any]
    status: str
    last_synced_at: datetime | None = None
