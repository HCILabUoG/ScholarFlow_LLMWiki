from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from llm_wiki.integrations.saas_client import SaaSClient
from llm_wiki.models import WikiPage
from llm_wiki.models.enums import PaperStatus, WikiPageStatus, WikiPageType
from llm_wiki.schemas.wiki_page import WikiPageUpdate
from llm_wiki.services.audit_service import AuditService
from llm_wiki.services.common import ApprovalRequiredError, NotFoundError, get_or_404, parse_uuid
from llm_wiki.services.knowledge_extraction_service import KnowledgeExtractionService
from llm_wiki.services.paper_service import PaperService
from llm_wiki.services.retrieval_service import RetrievalService
from llm_wiki.services.workspace_sync_service import WorkspaceSyncService


class WikiPageService:
    @staticmethod
    def get_wiki_page(db: Session, wiki_page_id: UUID | str) -> WikiPage:
        if isinstance(wiki_page_id, UUID):
            return get_or_404(db, WikiPage, wiki_page_id, "Wiki page")
        item_uuid = parse_uuid(str(wiki_page_id))
        if item_uuid is not None:
            item = db.get(WikiPage, item_uuid)
            if item is not None:
                return item
        item = db.scalars(
            select(WikiPage).where(WikiPage.external_wiki_page_id == str(wiki_page_id))
        ).first()
        if item is None:
            raise NotFoundError(f"Wiki page not found: {wiki_page_id}")
        return item

    @staticmethod
    def create_wiki_draft(
        db: Session,
        paper_id: str,
        external_workspace_id: str,
        page_type: WikiPageType = WikiPageType.GENERAL,
    ) -> WikiPage:
        paper = PaperService.get_paper(db, paper_id)
        workspace = WorkspaceSyncService.require_workspace_for_kb(
            db,
            external_workspace_id,
            paper.external_kb_id,
        )
        extraction = KnowledgeExtractionService.latest_for_paper(db, paper.id)
        extraction_json = (
            extraction.extraction_json
            if extraction is not None
            else KnowledgeExtractionService.empty_extraction(paper.abstract or paper.title)
        )
        title = f"{paper.title}"
        summary = extraction_json.get("summary") or paper.abstract or paper.title
        content = WikiPageService._render_markdown(
            paper=paper,
            workspace_title=workspace.title,
            extraction=extraction_json,
        )
        wiki_page = WikiPage(
            external_kb_id=paper.external_kb_id,
            external_workspace_id=external_workspace_id,
            owner_id=paper.owner_id,
            organization_id=paper.organization_id,
            page_type=page_type,
            title=title,
            summary=summary,
            content=content,
            source_paper_ids=[str(paper.id)],
            status=WikiPageStatus.DRAFT,
        )
        paper.status = PaperStatus.WIKI_DRAFT_GENERATED
        db.add_all([wiki_page, paper])
        AuditService.record(
            db,
            action="wiki_page.draft_created",
            resource_type="paper",
            resource_id=str(paper.id),
            details={"external_workspace_id": external_workspace_id},
        )
        db.commit()
        db.refresh(wiki_page)
        return wiki_page

    @staticmethod
    def update_wiki_page(db: Session, wiki_page_id: str, payload: WikiPageUpdate) -> WikiPage:
        wiki_page = WikiPageService.get_wiki_page(db, wiki_page_id)
        for field, value in payload.model_dump(exclude_unset=True).items():
            setattr(wiki_page, field, value)
        db.add(wiki_page)
        AuditService.record(
            db,
            action="wiki_page.updated",
            resource_type="wiki_page",
            resource_id=str(wiki_page.id),
        )
        db.commit()
        db.refresh(wiki_page)
        return wiki_page

    @staticmethod
    def push_draft_to_saas(
        db: Session,
        wiki_page_id: str,
        saas_client: SaaSClient,
    ) -> WikiPage:
        wiki_page = WikiPageService.get_wiki_page(db, wiki_page_id)
        payload = {
            "id": str(wiki_page.id),
            "external_wiki_page_id": wiki_page.external_wiki_page_id,
            "external_kb_id": wiki_page.external_kb_id,
            "external_workspace_id": wiki_page.external_workspace_id,
            "page_type": wiki_page.page_type.value,
            "title": wiki_page.title,
            "summary": wiki_page.summary,
            "content": wiki_page.content,
            "source_paper_ids": wiki_page.source_paper_ids,
            "status": wiki_page.status.value,
            "version": wiki_page.version,
        }
        response = saas_client.push_wiki_draft(
            wiki_page.external_kb_id,
            wiki_page.external_workspace_id,
            payload,
        )
        wiki_page.external_wiki_page_id = response.get(
            "external_wiki_page_id",
            wiki_page.external_wiki_page_id,
        )
        wiki_page.status = WikiPageStatus.PUSHED_TO_SAAS
        wiki_page.last_synced_at = datetime.now(UTC)
        db.add(wiki_page)
        AuditService.record(
            db,
            action="wiki_page.draft_pushed_to_saas",
            resource_type="wiki_page",
            resource_id=str(wiki_page.id),
            details={"external_wiki_page_id": wiki_page.external_wiki_page_id},
        )
        db.commit()
        db.refresh(wiki_page)
        return wiki_page

    @staticmethod
    def sync_review_decision(
        db: Session,
        wiki_page_id: str,
        saas_client: SaaSClient,
    ) -> WikiPage:
        wiki_page = WikiPageService.get_wiki_page(db, wiki_page_id)
        decision_id = wiki_page.external_wiki_page_id or str(wiki_page.id)
        decision = saas_client.get_review_decision(decision_id)
        if decision.title:
            wiki_page.title = decision.title
        if decision.summary:
            wiki_page.summary = decision.summary
        if decision.content:
            wiki_page.content = decision.content
            wiki_page.version += 1
        if decision.approved or decision.decision in {"approved", "reviewed"}:
            wiki_page.status = WikiPageStatus.REVIEWED
        elif decision.decision in {"rejected", "failed"}:
            wiki_page.status = WikiPageStatus.FAILED
        wiki_page.last_synced_at = datetime.now(UTC)
        db.add(wiki_page)
        AuditService.record(
            db,
            action="wiki_page.review_synced",
            resource_type="wiki_page",
            resource_id=str(wiki_page.id),
            details=decision.model_dump(),
        )
        db.commit()
        db.refresh(wiki_page)
        return wiki_page

    @staticmethod
    def publish_wiki_page(
        db: Session,
        wiki_page_id: str,
        saas_client: SaaSClient | None = None,
    ) -> WikiPage:
        wiki_page = WikiPageService.get_wiki_page(db, wiki_page_id)
        if wiki_page.status != WikiPageStatus.REVIEWED:
            raise ApprovalRequiredError("Wiki page must be reviewed before publication")

        approved = True
        if saas_client is not None:
            decision_id = wiki_page.external_wiki_page_id or str(wiki_page.id)
            decision = saas_client.get_publish_decision(decision_id)
            approved = decision.approved or decision.decision == "approved"
        if not approved:
            raise ApprovalRequiredError("SaaS/user approval is required before publishing wiki content")

        wiki_page.status = WikiPageStatus.PUBLISHED
        wiki_page.published_at = datetime.now(UTC)
        wiki_page.last_synced_at = datetime.now(UTC)
        db.add(wiki_page)
        if saas_client is not None and wiki_page.external_wiki_page_id:
            saas_client.update_wiki_page_status(wiki_page.external_wiki_page_id, "published")
        AuditService.record(
            db,
            action="wiki_page.published",
            resource_type="wiki_page",
            resource_id=str(wiki_page.id),
            details={"external_wiki_page_id": wiki_page.external_wiki_page_id},
        )
        db.commit()
        db.refresh(wiki_page)
        return wiki_page

    @staticmethod
    def archive_wiki_page(db: Session, wiki_page_id: str) -> WikiPage:
        wiki_page = WikiPageService.get_wiki_page(db, wiki_page_id)
        wiki_page.status = WikiPageStatus.ARCHIVED
        db.add(wiki_page)
        AuditService.record(
            db,
            action="wiki_page.archived",
            resource_type="wiki_page",
            resource_id=str(wiki_page.id),
        )
        db.commit()
        db.refresh(wiki_page)
        return wiki_page

    @staticmethod
    def search_wiki_pages(
        db: Session,
        external_kb_id: str,
        *,
        query: str | None = None,
        external_workspace_id: str | None = None,
        page_type: str | None = None,
        limit: int = 20,
    ) -> list[WikiPage]:
        return RetrievalService.keyword_search_wiki_pages(
            db,
            external_kb_id,
            query=query,
            external_workspace_id=external_workspace_id,
            page_type=page_type,
            limit=limit,
        )

    @staticmethod
    def _render_markdown(paper, workspace_title: str, extraction: dict) -> str:
        source_line = f"- {paper.title} (local paper id: {paper.id}; external id: {paper.external_paper_id or 'n/a'})"
        return "\n\n".join(
            [
                f"# {paper.title}",
                f"## Summary\n\n{extraction.get('summary') or paper.abstract or 'No summary available.'}",
                "## Key Concepts\n\n"
                + WikiPageService._render_list(extraction.get("keywords") or paper.keywords),
                f"## Research Context\n\nWorkspace: {workspace_title}. Source year: {paper.year or 'unknown'}.",
                "## Methods or Approach\n\n" + WikiPageService._render_list(extraction.get("methods")),
                "## Key Findings\n\n" + WikiPageService._render_list(extraction.get("findings")),
                "## Limitations\n\n" + WikiPageService._render_list(extraction.get("limitations")),
                "## Research Gaps\n\n" + WikiPageService._render_list(extraction.get("research_gaps")),
                "## Source Papers\n\n" + source_line,
                "## Notes for Review\n\nDraft generated from parsed metadata and extraction results. Verify terminology, evidence strength, and publication readiness in the SaaS review UI.",
            ]
        )

    @staticmethod
    def _render_list(items) -> str:
        values = [str(item).strip() for item in (items or []) if str(item).strip()]
        if not values:
            return "- Not extracted in MVP parser."
        return "\n".join(f"- {value}" for value in values[:10])
