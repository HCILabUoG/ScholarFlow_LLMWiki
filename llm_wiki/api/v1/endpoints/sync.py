from fastapi import APIRouter

from llm_wiki.api.deps import SaaSClientDep, ServiceAuth, SessionDep
from llm_wiki.api.v1.endpoints._errors import to_http_exception
from llm_wiki.schemas.knowledge_base import SyncedKnowledgeBaseRead
from llm_wiki.schemas.project import SyncedProjectRead
from llm_wiki.schemas.workspace import SyncedWorkspaceRead
from llm_wiki.services.knowledge_base_sync_service import KnowledgeBaseSyncService
from llm_wiki.services.project_sync_service import ProjectSyncService
from llm_wiki.services.workspace_sync_service import WorkspaceSyncService

router = APIRouter(prefix="/sync", tags=["sync"])


@router.post("/knowledge-bases/{external_kb_id}", response_model=SyncedKnowledgeBaseRead)
def sync_knowledge_base(
    external_kb_id: str,
    db: SessionDep,
    saas_client: SaaSClientDep,
    _: ServiceAuth,
) -> SyncedKnowledgeBaseRead:
    try:
        return SyncedKnowledgeBaseRead.model_validate(
            KnowledgeBaseSyncService.sync_knowledge_base(db, external_kb_id, saas_client)
        )
    except Exception as exc:
        raise to_http_exception(exc) from exc


@router.post(
    "/knowledge-bases/{external_kb_id}/workspaces",
    response_model=list[SyncedWorkspaceRead],
)
def sync_workspaces(
    external_kb_id: str,
    db: SessionDep,
    saas_client: SaaSClientDep,
    _: ServiceAuth,
) -> list[SyncedWorkspaceRead]:
    try:
        return [
            SyncedWorkspaceRead.model_validate(item)
            for item in WorkspaceSyncService.sync_workspaces_for_knowledge_base(
                db,
                external_kb_id,
                saas_client,
            )
        ]
    except Exception as exc:
        raise to_http_exception(exc) from exc


@router.post("/projects/{external_project_id}", response_model=SyncedProjectRead)
def sync_project(
    external_project_id: str,
    db: SessionDep,
    saas_client: SaaSClientDep,
    _: ServiceAuth,
) -> SyncedProjectRead:
    try:
        return SyncedProjectRead.model_validate(
            ProjectSyncService.sync_project_placeholder(db, external_project_id, saas_client)
        )
    except Exception as exc:
        raise to_http_exception(exc) from exc
