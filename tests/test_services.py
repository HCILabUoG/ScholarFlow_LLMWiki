import pytest

from llm_wiki.integrations.saas_client import MockSaaSClient
from llm_wiki.models import SyncedWorkspace
from llm_wiki.models.enums import WikiPageStatus, WikiPageType, WorkspaceType
from llm_wiki.schemas.paper import PaperCreate, PaperUpdate
from llm_wiki.schemas.saas import SaaSPublishDecision, SaaSReviewDecision
from llm_wiki.services.common import ApprovalRequiredError, ValidationError
from llm_wiki.services.knowledge_base_sync_service import KnowledgeBaseSyncService
from llm_wiki.services.knowledge_extraction_service import KnowledgeExtractionService
from llm_wiki.services.paper_parser_service import PaperParserService
from llm_wiki.services.paper_service import PaperService
from llm_wiki.services.wiki_page_service import WikiPageService
from llm_wiki.services.workspace_classification_service import WorkspaceClassificationService
from llm_wiki.services.workspace_sync_service import WorkspaceSyncService
from llm_wiki.services.workflow_service import WorkflowService


class PendingApprovalClient(MockSaaSClient):
    def get_review_decision(self, wiki_page_id: str) -> SaaSReviewDecision:
        return SaaSReviewDecision(wiki_page_id=wiki_page_id, decision="pending", approved=False)

    def get_publish_decision(self, wiki_page_id: str) -> SaaSPublishDecision:
        return SaaSPublishDecision(wiki_page_id=wiki_page_id, decision="pending", approved=False)


def test_sync_knowledge_base_updates_local_copy(db_session, saas_client) -> None:
    kb = KnowledgeBaseSyncService.sync_knowledge_base(db_session, "kb_001", saas_client)
    saas_client.data["knowledge_bases"][0]["title"] = "Updated KB"

    updated = KnowledgeBaseSyncService.sync_knowledge_base(db_session, "kb_001", saas_client)

    assert kb.id == updated.id
    assert updated.title == "Updated KB"


def test_sync_workspaces_and_reject_wrong_kb_assignment(db_session, saas_client, synced_context) -> None:
    workspaces = WorkspaceSyncService.list_local_workspaces(db_session, "kb_001")
    paper = PaperService.register_paper(
        db_session,
        PaperCreate(kb_id="kb_001", title="A method paper", abstract="method", year=2024),
    )
    db_session.add(
        SyncedWorkspace(
            external_workspace_id="ws_other",
            external_kb_id="kb_other",
            type=WorkspaceType.METHOD,
            title="Other",
            status="active",
        )
    )
    db_session.commit()

    assert len(workspaces) == 5
    with pytest.raises(ValidationError):
        PaperService.assign_paper_to_workspace(db_session, paper.id, "ws_other")


def test_paper_register_import_update_and_listing(db_session, saas_client, synced_context) -> None:
    paper = PaperService.register_paper(
        db_session,
        PaperCreate(kb_id="kb_001", title="Manual Paper", abstract="A method study.", year=2025),
    )
    imported = PaperService.import_paper_from_saas(db_session, "paper_saas_001", saas_client)
    updated = PaperService.update_paper(db_session, paper.id, PaperUpdate(venue="Test Venue"))

    assert updated.venue == "Test Venue"
    assert imported.external_paper_id == "paper_saas_001"
    assert len(PaperService.list_papers_by_knowledge_base(db_session, "kb_001")) == 2


def test_parser_classification_extraction_and_assignment(db_session, registered_paper) -> None:
    parsed = PaperParserService.parse_paper(db_session, str(registered_paper.id))
    classification = WorkspaceClassificationService.classify_paper(db_session, str(registered_paper.id))
    extraction = KnowledgeExtractionService.extract_from_paper(db_session, str(registered_paper.id))

    workspace_ids = {suggestion.external_workspace_id for suggestion in classification.suggestions}
    assigned = PaperService.list_papers_by_workspace(db_session, next(iter(workspace_ids)))

    assert parsed.parse_quality_score > 0
    assert "ws_method" in workspace_ids
    assert extraction.extraction_json["summary"]
    assert registered_paper.id in [paper.id for paper in assigned]


def test_classifier_handles_theory_method_and_study(db_session, synced_context) -> None:
    theory = PaperService.register_paper(
        db_session,
        PaperCreate(kb_id="kb_001", title="A Theory Framework", abstract="A model and theory.", year=2020),
    )
    method = PaperService.register_paper(
        db_session,
        PaperCreate(kb_id="kb_001", title="A Protocol", abstract="A method and protocol.", year=2020),
    )
    study = PaperService.register_paper(
        db_session,
        PaperCreate(kb_id="kb_001", title="An Experiment", abstract="A survey study with participants.", year=2020),
    )

    assert WorkspaceClassificationService.classify_paper(db_session, str(theory.id)).suggestions[0].workspace_type == "theory"
    assert WorkspaceClassificationService.classify_paper(db_session, str(method.id)).suggestions[0].workspace_type == "method"
    assert WorkspaceClassificationService.classify_paper(db_session, str(study.id)).suggestions[0].workspace_type == "existing_study"


def test_wiki_draft_review_publish_and_search(db_session, saas_client, registered_paper) -> None:
    PaperParserService.parse_paper(db_session, str(registered_paper.id))
    KnowledgeExtractionService.extract_from_paper(db_session, str(registered_paper.id))
    wiki_page = WikiPageService.create_wiki_draft(
        db_session,
        str(registered_paper.id),
        "ws_method",
        WikiPageType.METHOD,
    )

    pushed = WikiPageService.push_draft_to_saas(db_session, str(wiki_page.id), saas_client)
    reviewed = WikiPageService.sync_review_decision(db_session, str(pushed.id), saas_client)
    reviewed_status = reviewed.status
    published = WikiPageService.publish_wiki_page(db_session, str(reviewed.id), saas_client)
    results = WikiPageService.search_wiki_pages(db_session, "kb_001", query="literature automation")

    assert "# A Framework" in wiki_page.content
    assert reviewed_status == WikiPageStatus.REVIEWED
    assert published.status == WikiPageStatus.PUBLISHED
    assert [page.id for page in results] == [published.id]


def test_publish_blocked_without_approval(db_session, registered_paper) -> None:
    wiki_page = WikiPageService.create_wiki_draft(
        db_session,
        str(registered_paper.id),
        "ws_method",
        WikiPageType.METHOD,
    )

    with pytest.raises(ApprovalRequiredError):
        WikiPageService.publish_wiki_page(db_session, str(wiki_page.id), PendingApprovalClient())


def test_workflow_stops_before_publish_without_errors(db_session, saas_client, registered_paper) -> None:
    state = WorkflowService.run_paper_to_wiki(
        db_session,
        external_kb_id="kb_001",
        paper_id=str(registered_paper.id),
        saas_client=saas_client,
    )

    assert state.errors == []
    assert state.wiki_page_id
    assert state.review_status == "pending"
