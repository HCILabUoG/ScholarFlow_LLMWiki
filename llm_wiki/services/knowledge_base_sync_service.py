from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from llm_wiki.integrations.saas_client import SaaSClient
from llm_wiki.models import SyncedKnowledgeBase
from llm_wiki.services.audit_service import AuditService
from llm_wiki.services.common import NotFoundError


class KnowledgeBaseSyncService:
    @staticmethod
    def sync_knowledge_base(
        db: Session,
        external_kb_id: str,
        saas_client: SaaSClient,
    ) -> SyncedKnowledgeBase:
        remote = saas_client.get_knowledge_base(external_kb_id)
        kb = KnowledgeBaseSyncService.get_local_knowledge_base(db, external_kb_id, required=False)
        now = datetime.now(UTC)
        values = {
            "external_kb_id": remote.id,
            "owner_id": remote.owner_id,
            "organization_id": remote.organization_id,
            "title": remote.title,
            "description": remote.description,
            "research_scope": remote.research_scope,
            "status": remote.status,
            "last_synced_at": now,
        }
        if kb is None:
            kb = SyncedKnowledgeBase(**values)
        else:
            for field, value in values.items():
                setattr(kb, field, value)
        db.add(kb)
        AuditService.record(
            db,
            action="knowledge_base.synced",
            resource_type="knowledge_base",
            resource_id=remote.id,
            details={"title": remote.title},
        )
        db.commit()
        db.refresh(kb)
        return kb

    @staticmethod
    def get_local_knowledge_base(
        db: Session,
        external_kb_id: str,
        *,
        required: bool = True,
    ) -> SyncedKnowledgeBase | None:
        kb = db.scalars(
            select(SyncedKnowledgeBase).where(SyncedKnowledgeBase.external_kb_id == external_kb_id)
        ).one_or_none()
        if kb is None and required:
            raise NotFoundError(f"Knowledge base has not been synced: {external_kb_id}")
        return kb

    @staticmethod
    def refresh_knowledge_base(
        db: Session,
        external_kb_id: str,
        saas_client: SaaSClient,
    ) -> SyncedKnowledgeBase:
        return KnowledgeBaseSyncService.sync_knowledge_base(db, external_kb_id, saas_client)
