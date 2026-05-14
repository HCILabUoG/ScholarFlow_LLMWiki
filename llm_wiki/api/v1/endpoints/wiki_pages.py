from fastapi import APIRouter

from llm_wiki.api.deps import SaaSClientDep, ServiceAuth, SessionDep
from llm_wiki.api.v1.endpoints._errors import to_http_exception
from llm_wiki.schemas.wiki_page import WikiPageRead, WikiPageUpdate
from llm_wiki.schemas.workflow import PaperToWikiRequest, WorkflowState
from llm_wiki.services.wiki_page_service import WikiPageService
from llm_wiki.services.workflow_service import WorkflowService

router = APIRouter(tags=["wiki-pages"])


@router.get("/wiki-pages/{wiki_page_id}", response_model=WikiPageRead)
def get_wiki_page(wiki_page_id: str, db: SessionDep, _: ServiceAuth) -> WikiPageRead:
    try:
        return WikiPageRead.model_validate(WikiPageService.get_wiki_page(db, wiki_page_id))
    except Exception as exc:
        raise to_http_exception(exc) from exc


@router.patch("/wiki-pages/{wiki_page_id}", response_model=WikiPageRead)
def update_wiki_page(
    wiki_page_id: str,
    payload: WikiPageUpdate,
    db: SessionDep,
    _: ServiceAuth,
) -> WikiPageRead:
    try:
        return WikiPageRead.model_validate(
            WikiPageService.update_wiki_page(db, wiki_page_id, payload)
        )
    except Exception as exc:
        raise to_http_exception(exc) from exc


@router.post("/wiki-pages/{wiki_page_id}/push-draft", response_model=WikiPageRead)
def push_draft(
    wiki_page_id: str,
    db: SessionDep,
    saas_client: SaaSClientDep,
    _: ServiceAuth,
) -> WikiPageRead:
    try:
        return WikiPageRead.model_validate(
            WikiPageService.push_draft_to_saas(db, wiki_page_id, saas_client)
        )
    except Exception as exc:
        raise to_http_exception(exc) from exc


@router.post("/wiki-pages/{wiki_page_id}/sync-review", response_model=WikiPageRead)
def sync_review(
    wiki_page_id: str,
    db: SessionDep,
    saas_client: SaaSClientDep,
    _: ServiceAuth,
) -> WikiPageRead:
    try:
        return WikiPageRead.model_validate(
            WikiPageService.sync_review_decision(db, wiki_page_id, saas_client)
        )
    except Exception as exc:
        raise to_http_exception(exc) from exc


@router.post("/wiki-pages/{wiki_page_id}/publish", response_model=WikiPageRead)
def publish_wiki_page(
    wiki_page_id: str,
    db: SessionDep,
    saas_client: SaaSClientDep,
    _: ServiceAuth,
) -> WikiPageRead:
    try:
        return WikiPageRead.model_validate(
            WikiPageService.publish_wiki_page(db, wiki_page_id, saas_client)
        )
    except Exception as exc:
        raise to_http_exception(exc) from exc


@router.post("/wiki-pages/{wiki_page_id}/archive", response_model=WikiPageRead)
def archive_wiki_page(wiki_page_id: str, db: SessionDep, _: ServiceAuth) -> WikiPageRead:
    try:
        return WikiPageRead.model_validate(WikiPageService.archive_wiki_page(db, wiki_page_id))
    except Exception as exc:
        raise to_http_exception(exc) from exc


@router.get("/knowledge-bases/{external_kb_id}/wiki-pages", response_model=list[WikiPageRead])
def list_published_wiki_pages(
    external_kb_id: str,
    db: SessionDep,
    _: ServiceAuth,
    external_workspace_id: str | None = None,
    page_type: str | None = None,
    limit: int = 20,
) -> list[WikiPageRead]:
    try:
        return [
            WikiPageRead.model_validate(page)
            for page in WikiPageService.search_wiki_pages(
                db,
                external_kb_id,
                external_workspace_id=external_workspace_id,
                page_type=page_type,
                limit=limit,
            )
        ]
    except Exception as exc:
        raise to_http_exception(exc) from exc


@router.get("/knowledge-bases/{external_kb_id}/wiki-pages/search", response_model=list[WikiPageRead])
def search_wiki_pages(
    external_kb_id: str,
    db: SessionDep,
    _: ServiceAuth,
    q: str | None = None,
    external_workspace_id: str | None = None,
    page_type: str | None = None,
    limit: int = 20,
) -> list[WikiPageRead]:
    try:
        return [
            WikiPageRead.model_validate(page)
            for page in WikiPageService.search_wiki_pages(
                db,
                external_kb_id,
                query=q,
                external_workspace_id=external_workspace_id,
                page_type=page_type,
                limit=limit,
            )
        ]
    except Exception as exc:
        raise to_http_exception(exc) from exc


@router.post("/run/paper-to-wiki", response_model=WorkflowState)
def run_paper_to_wiki(
    payload: PaperToWikiRequest,
    db: SessionDep,
    saas_client: SaaSClientDep,
    _: ServiceAuth,
) -> WorkflowState:
    return WorkflowService.run_paper_to_wiki(
        db,
        external_kb_id=payload.external_kb_id,
        paper_id=payload.paper_id,
        saas_client=saas_client,
        push_draft=payload.push_draft,
    )
