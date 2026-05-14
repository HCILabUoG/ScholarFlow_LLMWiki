from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from llm_wiki.integrations.saas_client import SaaSClient
from llm_wiki.models import SyncedWorkspace
from llm_wiki.services.audit_service import AuditService
from llm_wiki.services.common import NotFoundError, ValidationError
from llm_wiki.services.knowledge_base_sync_service import KnowledgeBaseSyncService


class WorkspaceSyncService:
    @staticmethod
    def sync_workspaces_for_knowledge_base(
        db: Session,
        external_kb_id: str,
        saas_client: SaaSClient,
    ) -> list[SyncedWorkspace]:
        KnowledgeBaseSyncService.get_local_knowledge_base(db, external_kb_id)
        remote_workspaces = saas_client.list_workspaces(external_kb_id)
        synced: list[SyncedWorkspace] = []
        now = datetime.now(UTC)
        for remote in remote_workspaces:
            if remote.knowledge_base_id != external_kb_id:
                raise ValidationError(
                    f"Workspace {remote.id} does not belong to knowledge base {external_kb_id}"
                )
            workspace = WorkspaceSyncService.get_local_workspace(
                db,
                remote.id,
                required=False,
            )
            values = {
                "external_workspace_id": remote.id,
                "external_kb_id": remote.knowledge_base_id,
                "owner_id": remote.owner_id,
                "organization_id": remote.organization_id,
                "type": remote.type,
                "title": remote.title,
                "description": remote.description,
                "status": remote.status,
                "last_synced_at": now,
            }
            if workspace is None:
                workspace = SyncedWorkspace(**values)
            else:
                for field, value in values.items():
                    setattr(workspace, field, value)
            db.add(workspace)
            synced.append(workspace)
        AuditService.record(
            db,
            action="workspace.synced",
            resource_type="knowledge_base",
            resource_id=external_kb_id,
            details={"workspace_count": len(synced)},
        )
        db.commit()
        for workspace in synced:
            db.refresh(workspace)
        return synced

    @staticmethod
    def get_local_workspace(
        db: Session,
        external_workspace_id: str,
        *,
        required: bool = True,
    ) -> SyncedWorkspace | None:
        workspace = db.scalars(
            select(SyncedWorkspace).where(
                SyncedWorkspace.external_workspace_id == external_workspace_id
            )
        ).first()
        if workspace is None and required:
            raise NotFoundError(f"Workspace has not been synced: {external_workspace_id}")
        return workspace

    @staticmethod
    def list_local_workspaces(db: Session, external_kb_id: str) -> list[SyncedWorkspace]:
        return list(
            db.scalars(
                select(SyncedWorkspace)
                .where(SyncedWorkspace.external_kb_id == external_kb_id)
                .order_by(SyncedWorkspace.title.asc())
            )
        )

    @staticmethod
    def require_workspace_for_kb(
        db: Session,
        external_workspace_id: str,
        external_kb_id: str,
    ) -> SyncedWorkspace:
        workspace = WorkspaceSyncService.get_local_workspace(db, external_workspace_id)
        if workspace.external_kb_id != external_kb_id:
            raise ValidationError(
                f"Workspace {external_workspace_id} does not belong to knowledge base {external_kb_id}"
            )
        return workspace
