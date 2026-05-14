from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from llm_wiki.integrations.saas_client import SaaSClient
from llm_wiki.models import Paper, PaperWorkspaceAssignment
from llm_wiki.models.enums import AssignmentType, PaperStatus, SourceType
from llm_wiki.schemas.paper import PaperCreate, PaperUpdate
from llm_wiki.services.audit_service import AuditService
from llm_wiki.services.common import NotFoundError, get_or_404, parse_uuid
from llm_wiki.services.workspace_sync_service import WorkspaceSyncService


class PaperService:
    @staticmethod
    def register_paper(db: Session, payload: PaperCreate) -> Paper:
        values = payload.model_dump(by_alias=False)
        paper = Paper(**values, status=PaperStatus.REGISTERED)
        db.add(paper)
        AuditService.record(
            db,
            action="paper.registered",
            resource_type="paper",
            resource_id=str(paper.id),
            details={"external_kb_id": paper.external_kb_id, "title": paper.title},
        )
        db.commit()
        db.refresh(paper)
        return paper

    @staticmethod
    def import_paper_from_saas(
        db: Session,
        external_paper_id: str,
        saas_client: SaaSClient,
    ) -> Paper:
        remote = saas_client.get_paper_metadata(external_paper_id)
        if not remote.knowledge_base_id:
            raise NotFoundError(f"SaaS paper does not include a knowledge base id: {external_paper_id}")
        paper = db.scalars(
            select(Paper).where(Paper.external_paper_id == external_paper_id)
        ).first()
        values = {
            "external_paper_id": remote.id,
            "external_kb_id": remote.knowledge_base_id,
            "owner_id": remote.owner_id,
            "organization_id": remote.organization_id,
            "title": remote.title,
            "authors": remote.authors,
            "year": remote.year,
            "venue": remote.venue,
            "doi": remote.doi,
            "url": remote.url,
            "abstract": remote.abstract,
            "keywords": remote.keywords,
            "source_type": SourceType.SAAS,
            "source_uri": remote.source_uri,
            "raw_text": remote.raw_text,
            "status": PaperStatus.REGISTERED,
        }
        if paper is None:
            paper = Paper(**values)
        else:
            for field, value in values.items():
                setattr(paper, field, value)
        db.add(paper)
        AuditService.record(
            db,
            action="paper.imported_from_saas",
            resource_type="paper",
            resource_id=remote.id,
            details={"external_kb_id": remote.knowledge_base_id},
        )
        db.commit()
        db.refresh(paper)
        return paper

    @staticmethod
    def get_paper(db: Session, paper_id: UUID | str) -> Paper:
        if isinstance(paper_id, UUID):
            return get_or_404(db, Paper, paper_id, "Paper")
        item_uuid = parse_uuid(str(paper_id))
        if item_uuid is not None:
            paper = db.get(Paper, item_uuid)
            if paper is not None:
                return paper
        paper = db.scalars(select(Paper).where(Paper.external_paper_id == str(paper_id))).first()
        if paper is None:
            raise NotFoundError(f"Paper not found: {paper_id}")
        return paper

    @staticmethod
    def update_paper(db: Session, paper_id: UUID | str, payload: PaperUpdate) -> Paper:
        paper = PaperService.get_paper(db, paper_id)
        for field, value in payload.model_dump(exclude_unset=True).items():
            setattr(paper, field, value)
        db.add(paper)
        AuditService.record(
            db,
            action="paper.updated",
            resource_type="paper",
            resource_id=str(paper.id),
        )
        db.commit()
        db.refresh(paper)
        return paper

    @staticmethod
    def assign_paper_to_workspace(
        db: Session,
        paper_id: UUID | str,
        external_workspace_id: str,
        *,
        assignment_type: AssignmentType = AssignmentType.AGENT_SUGGESTED,
        confidence: float = 0.0,
        rationale: str | None = None,
        assigned_by: str = "llm_wiki",
    ) -> PaperWorkspaceAssignment:
        paper = PaperService.get_paper(db, paper_id)
        WorkspaceSyncService.require_workspace_for_kb(
            db,
            external_workspace_id,
            paper.external_kb_id,
        )
        assignment = db.scalars(
            select(PaperWorkspaceAssignment).where(
                PaperWorkspaceAssignment.paper_id == paper.id,
                PaperWorkspaceAssignment.external_workspace_id == external_workspace_id,
            )
        ).one_or_none()
        if assignment is None:
            assignment = PaperWorkspaceAssignment(
                paper_id=paper.id,
                external_workspace_id=external_workspace_id,
            )
        assignment.assignment_type = assignment_type
        assignment.confidence = confidence
        assignment.rationale = rationale
        assignment.assigned_by = assigned_by
        db.add(assignment)
        AuditService.record(
            db,
            action="paper.workspace_assigned",
            resource_type="paper",
            resource_id=str(paper.id),
            details={"external_workspace_id": external_workspace_id, "confidence": confidence},
        )
        db.commit()
        db.refresh(assignment)
        return assignment

    @staticmethod
    def list_papers_by_knowledge_base(db: Session, external_kb_id: str) -> list[Paper]:
        return list(
            db.scalars(
                select(Paper)
                .where(Paper.external_kb_id == external_kb_id)
                .order_by(Paper.created_at.desc())
            )
        )

    @staticmethod
    def list_papers_by_workspace(db: Session, external_workspace_id: str) -> list[Paper]:
        return list(
            db.scalars(
                select(Paper)
                .join(PaperWorkspaceAssignment)
                .where(PaperWorkspaceAssignment.external_workspace_id == external_workspace_id)
                .order_by(Paper.created_at.desc())
            )
        )
