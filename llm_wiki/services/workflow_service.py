from sqlalchemy.orm import Session

from llm_wiki.integrations.saas_client import SaaSClient
from llm_wiki.models.enums import WikiPageType
from llm_wiki.schemas.workflow import WorkflowState
from llm_wiki.services.knowledge_base_sync_service import KnowledgeBaseSyncService
from llm_wiki.services.knowledge_extraction_service import KnowledgeExtractionService
from llm_wiki.services.paper_parser_service import PaperParserService
from llm_wiki.services.paper_service import PaperService
from llm_wiki.services.wiki_page_service import WikiPageService
from llm_wiki.services.workspace_classification_service import WorkspaceClassificationService
from llm_wiki.services.workspace_sync_service import WorkspaceSyncService


class WorkflowService:
    LANGGRAPH_NODE_NAMES = [
        "sync_kb_context",
        "parse_paper",
        "classify_workspace",
        "extract_knowledge",
        "generate_wiki_draft",
        "push_draft_to_saas",
        "wait_for_saas_review",
        "publish_wiki_page",
    ]

    @staticmethod
    def run_parse_classify_extract(
        db: Session,
        *,
        paper_id: str,
        saas_client: SaaSClient | None = None,
    ) -> WorkflowState:
        paper = PaperService.get_paper(db, paper_id)
        state = WorkflowState(external_kb_id=paper.external_kb_id, paper_id=str(paper.id))
        try:
            parsed = PaperParserService.parse_paper(db, str(paper.id))
            state.parsed_result = {
                "parse_quality_score": parsed.parse_quality_score,
                "sections": list(parsed.sections.keys()),
            }
            classification = WorkspaceClassificationService.classify_paper(
                db,
                str(paper.id),
                push_to_saas=saas_client is not None,
                saas_client=saas_client,
            )
            state.classification_result = classification.model_dump()
            state.external_workspace_ids = [
                suggestion.external_workspace_id for suggestion in classification.suggestions
            ]
            extraction = KnowledgeExtractionService.extract_from_paper(db, str(paper.id))
            state.extraction_result = extraction.extraction_json
        except Exception as exc:
            state.errors.append(str(exc))
        return state

    @staticmethod
    def run_draft_generation(
        db: Session,
        *,
        paper_id: str,
        external_workspace_id: str,
        page_type: WikiPageType = WikiPageType.GENERAL,
    ) -> WorkflowState:
        paper = PaperService.get_paper(db, paper_id)
        state = WorkflowState(external_kb_id=paper.external_kb_id, paper_id=str(paper.id))
        try:
            wiki_page = WikiPageService.create_wiki_draft(
                db,
                str(paper.id),
                external_workspace_id,
                page_type,
            )
            state.wiki_page_id = str(wiki_page.id)
            state.external_workspace_ids = [external_workspace_id]
        except Exception as exc:
            state.errors.append(str(exc))
        return state

    @staticmethod
    def run_paper_to_wiki(
        db: Session,
        *,
        external_kb_id: str,
        paper_id: str,
        saas_client: SaaSClient,
        push_draft: bool = True,
    ) -> WorkflowState:
        state = WorkflowState(external_kb_id=external_kb_id, paper_id=paper_id)
        try:
            KnowledgeBaseSyncService.sync_knowledge_base(db, external_kb_id, saas_client)
            WorkspaceSyncService.sync_workspaces_for_knowledge_base(db, external_kb_id, saas_client)
            paper = PaperService.get_paper(db, paper_id)
            if paper.external_kb_id != external_kb_id:
                raise ValueError(
                    f"Paper {paper.id} belongs to {paper.external_kb_id}, not {external_kb_id}"
                )
            state.paper_id = str(paper.id)
            parsed = PaperParserService.parse_paper(db, str(paper.id))
            state.parsed_result = {
                "parse_quality_score": parsed.parse_quality_score,
                "sections": list(parsed.sections.keys()),
            }
            classification = WorkspaceClassificationService.classify_paper(
                db,
                str(paper.id),
                push_to_saas=True,
                saas_client=saas_client,
            )
            state.classification_result = classification.model_dump()
            state.external_workspace_ids = [
                suggestion.external_workspace_id for suggestion in classification.suggestions
            ]
            extraction = KnowledgeExtractionService.extract_from_paper(db, str(paper.id))
            state.extraction_result = extraction.extraction_json
            if state.external_workspace_ids:
                page_type = WorkflowService._page_type_for_workspace(
                    state.classification_result["suggestions"][0]["workspace_type"]
                )
                wiki_page = WikiPageService.create_wiki_draft(
                    db,
                    str(paper.id),
                    state.external_workspace_ids[0],
                    page_type,
                )
                state.wiki_page_id = str(wiki_page.id)
                if push_draft:
                    wiki_page = WikiPageService.push_draft_to_saas(db, str(wiki_page.id), saas_client)
                    state.external_wiki_page_id = wiki_page.external_wiki_page_id
            state.review_status = "pending"
        except Exception as exc:
            state.errors.append(str(exc))
        return state

    @staticmethod
    def _page_type_for_workspace(workspace_type: str) -> WikiPageType:
        mapping = {
            "theory": WikiPageType.THEORY,
            "existing_study": WikiPageType.STUDY,
            "method": WikiPageType.METHOD,
            "frontier_update": WikiPageType.FRONTIER_UPDATE,
            "research_gap": WikiPageType.RESEARCH_GAP,
        }
        return mapping.get(str(workspace_type), WikiPageType.GENERAL)
