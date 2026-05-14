from fastapi import APIRouter

from llm_wiki.api.deps import SaaSClientDep, ServiceAuth, SessionDep
from llm_wiki.api.v1.endpoints._errors import to_http_exception
from llm_wiki.models.enums import WikiPageType
from llm_wiki.schemas.classification import WorkspaceClassificationResult
from llm_wiki.schemas.extraction import PaperExtractionRead
from llm_wiki.schemas.paper import PaperCreate, PaperRead, PaperUpdate
from llm_wiki.schemas.wiki_page import WikiPageRead
from llm_wiki.schemas.workflow import WorkflowState
from llm_wiki.services.knowledge_extraction_service import KnowledgeExtractionService
from llm_wiki.services.paper_parser_service import PaperParserService
from llm_wiki.services.paper_service import PaperService
from llm_wiki.services.wiki_page_service import WikiPageService
from llm_wiki.services.workspace_classification_service import WorkspaceClassificationService
from llm_wiki.services.workflow_service import WorkflowService

router = APIRouter(prefix="/papers", tags=["papers"])


@router.post("", response_model=PaperRead, status_code=201)
def register_paper(payload: PaperCreate, db: SessionDep, _: ServiceAuth) -> PaperRead:
    try:
        return PaperRead.model_validate(PaperService.register_paper(db, payload))
    except Exception as exc:
        raise to_http_exception(exc) from exc


@router.post("/import-from-saas/{external_paper_id}", response_model=PaperRead, status_code=201)
def import_paper_from_saas(
    external_paper_id: str,
    db: SessionDep,
    saas_client: SaaSClientDep,
    _: ServiceAuth,
) -> PaperRead:
    try:
        return PaperRead.model_validate(
            PaperService.import_paper_from_saas(db, external_paper_id, saas_client)
        )
    except Exception as exc:
        raise to_http_exception(exc) from exc


@router.get("/{paper_id}", response_model=PaperRead)
def get_paper(paper_id: str, db: SessionDep, _: ServiceAuth) -> PaperRead:
    try:
        return PaperRead.model_validate(PaperService.get_paper(db, paper_id))
    except Exception as exc:
        raise to_http_exception(exc) from exc


@router.patch("/{paper_id}", response_model=PaperRead)
def update_paper(
    paper_id: str,
    payload: PaperUpdate,
    db: SessionDep,
    _: ServiceAuth,
) -> PaperRead:
    try:
        return PaperRead.model_validate(PaperService.update_paper(db, paper_id, payload))
    except Exception as exc:
        raise to_http_exception(exc) from exc


@router.post("/{paper_id}/parse")
def parse_paper(paper_id: str, db: SessionDep, _: ServiceAuth) -> dict:
    try:
        parsed = PaperParserService.parse_paper(db, paper_id)
        return {
            "title": parsed.title,
            "sections": parsed.sections,
            "parse_quality_score": parsed.parse_quality_score,
        }
    except Exception as exc:
        raise to_http_exception(exc) from exc


@router.post("/{paper_id}/classify", response_model=WorkspaceClassificationResult)
def classify_paper(
    paper_id: str,
    db: SessionDep,
    saas_client: SaaSClientDep,
    _: ServiceAuth,
    push_to_saas: bool = False,
) -> WorkspaceClassificationResult:
    try:
        return WorkspaceClassificationService.classify_paper(
            db,
            paper_id,
            push_to_saas=push_to_saas,
            saas_client=saas_client,
        )
    except Exception as exc:
        raise to_http_exception(exc) from exc


@router.post("/{paper_id}/extract", response_model=PaperExtractionRead)
def extract_paper(paper_id: str, db: SessionDep, _: ServiceAuth) -> PaperExtractionRead:
    try:
        return PaperExtractionRead.model_validate(
            KnowledgeExtractionService.extract_from_paper(db, paper_id)
        )
    except Exception as exc:
        raise to_http_exception(exc) from exc


@router.post("/{paper_id}/process", response_model=WorkflowState)
def process_paper(
    paper_id: str,
    db: SessionDep,
    saas_client: SaaSClientDep,
    _: ServiceAuth,
) -> WorkflowState:
    return WorkflowService.run_parse_classify_extract(
        db,
        paper_id=paper_id,
        saas_client=saas_client,
    )


@router.post("/{paper_id}/generate-wiki-draft", response_model=WikiPageRead)
def generate_wiki_draft(
    paper_id: str,
    external_workspace_id: str,
    db: SessionDep,
    _: ServiceAuth,
    page_type: WikiPageType = WikiPageType.GENERAL,
) -> WikiPageRead:
    try:
        return WikiPageRead.model_validate(
            WikiPageService.create_wiki_draft(db, paper_id, external_workspace_id, page_type)
        )
    except Exception as exc:
        raise to_http_exception(exc) from exc
