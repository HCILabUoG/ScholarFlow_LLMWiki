from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from llm_wiki.integrations.saas_client import SaaSClient
from llm_wiki.models import SyncedProject
from llm_wiki.services.audit_service import AuditService
from llm_wiki.services.common import NotFoundError


class ProjectSyncService:
    @staticmethod
    def sync_project_placeholder(
        db: Session,
        external_project_id: str,
        saas_client: SaaSClient,
    ) -> SyncedProject:
        remote = saas_client.get_project(external_project_id)
        project = ProjectSyncService.get_local_project(db, external_project_id, required=False)
        values = {
            "external_project_id": remote.id,
            "owner_id": remote.owner_id,
            "organization_id": remote.organization_id,
            "title": remote.title,
            "target": remote.target,
            "project_type": remote.project_type,
            "linked_knowledge_bases": remote.linked_knowledge_bases,
            "selected_workspaces": remote.selected_workspaces,
            "retrieval_scope": remote.retrieval_scope,
            "status": remote.status,
            "last_synced_at": datetime.now(UTC),
        }
        if project is None:
            project = SyncedProject(**values)
        else:
            for field, value in values.items():
                setattr(project, field, value)
        db.add(project)
        AuditService.record(
            db,
            action="project.synced",
            resource_type="project",
            resource_id=remote.id,
            details={"placeholder": True},
        )
        db.commit()
        db.refresh(project)
        return project

    @staticmethod
    def get_local_project(
        db: Session,
        external_project_id: str,
        *,
        required: bool = True,
    ) -> SyncedProject | None:
        project = db.scalars(
            select(SyncedProject).where(SyncedProject.external_project_id == external_project_id)
        ).one_or_none()
        if project is None and required:
            raise NotFoundError(f"Project has not been synced: {external_project_id}")
        return project
