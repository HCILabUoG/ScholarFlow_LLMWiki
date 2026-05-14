from datetime import datetime

from llm_wiki.models.enums import WorkspaceType
from llm_wiki.schemas.common import ReadModel


class SyncedWorkspaceRead(ReadModel):
    external_workspace_id: str
    external_kb_id: str
    owner_id: str | None = None
    organization_id: str | None = None
    type: WorkspaceType
    title: str
    description: str | None = None
    status: str
    last_synced_at: datetime | None = None
