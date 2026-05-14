from datetime import datetime
from typing import Any

from llm_wiki.schemas.common import APIModel, ReadModel


class SyncedKnowledgeBaseRead(ReadModel):
    external_kb_id: str
    owner_id: str | None = None
    organization_id: str | None = None
    title: str
    description: str | None = None
    research_scope: dict[str, Any]
    status: str
    last_synced_at: datetime | None = None


class KnowledgeBaseSyncResult(APIModel):
    knowledge_base: SyncedKnowledgeBaseRead
    synced: bool = True
