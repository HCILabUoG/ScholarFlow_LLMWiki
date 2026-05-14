import json
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Annotated

import typer
from sqlalchemy.orm import Session

from llm_wiki.db.init_db import init_db
from llm_wiki.db.session import SessionLocal
from llm_wiki.integrations.saas_client import get_saas_client
from llm_wiki.models.enums import WikiPageType
from llm_wiki.schemas.knowledge_base import SyncedKnowledgeBaseRead
from llm_wiki.schemas.paper import PaperCreate, PaperRead
from llm_wiki.schemas.wiki_page import WikiPageRead
from llm_wiki.schemas.workspace import SyncedWorkspaceRead
from llm_wiki.schemas.workflow import WorkflowState
from llm_wiki.services.common import ApprovalRequiredError, NotFoundError, ValidationError
from llm_wiki.services.knowledge_base_sync_service import KnowledgeBaseSyncService
from llm_wiki.services.knowledge_extraction_service import KnowledgeExtractionService
from llm_wiki.services.paper_parser_service import PaperParserService
from llm_wiki.services.paper_service import PaperService
from llm_wiki.services.wiki_page_service import WikiPageService
from llm_wiki.services.workspace_classification_service import WorkspaceClassificationService
from llm_wiki.services.workspace_sync_service import WorkspaceSyncService
from llm_wiki.services.workflow_service import WorkflowService

app = typer.Typer(help="LLM Wiki backend/CLI workflows for ScholarFlow.")
kb_app = typer.Typer(help="Knowledge base synchronization commands.")
workspace_app = typer.Typer(help="Workspace synchronization commands.")
paper_app = typer.Typer(help="Paper registration and processing commands.")
wiki_app = typer.Typer(help="Wiki draft, review, publish, and search commands.")
run_app = typer.Typer(help="End-to-end workflow commands.")
db_app = typer.Typer(help="Local database helpers.")

app.add_typer(kb_app, name="kb")
app.add_typer(workspace_app, name="workspace")
app.add_typer(paper_app, name="paper")
app.add_typer(wiki_app, name="wiki")
app.add_typer(run_app, name="run")
app.add_typer(db_app, name="db")


@contextmanager
def db_session() -> Iterator[Session]:
    init_db()
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def echo_json(value) -> None:
    if hasattr(value, "model_dump"):
        payload = value.model_dump(mode="json")
    elif isinstance(value, list):
        payload = [
            item.model_dump(mode="json") if hasattr(item, "model_dump") else item
            for item in value
        ]
    else:
        payload = value
    typer.echo(json.dumps(payload, indent=2, sort_keys=True))


def split_csv(value: str | None) -> list[str]:
    if not value:
        return []
    return [item.strip() for item in value.split(",") if item.strip()]


def handle_cli_error(exc: Exception) -> None:
    if isinstance(exc, (NotFoundError, ValidationError, ApprovalRequiredError)):
        typer.echo(f"Error: {exc}", err=True)
        raise typer.Exit(code=1) from exc
    raise exc


@db_app.command("init")
def init_database() -> None:
    init_db()
    typer.echo("Database initialized")


@kb_app.command("sync")
def sync_kb(kb_id: Annotated[str, typer.Option("--kb-id")]) -> None:
    try:
        with db_session() as db:
            kb = KnowledgeBaseSyncService.sync_knowledge_base(db, kb_id, get_saas_client())
            echo_json(SyncedKnowledgeBaseRead.model_validate(kb))
    except Exception as exc:
        handle_cli_error(exc)


@kb_app.command("show")
def show_kb(kb_id: Annotated[str, typer.Option("--kb-id")]) -> None:
    try:
        with db_session() as db:
            kb = KnowledgeBaseSyncService.get_local_knowledge_base(db, kb_id)
            echo_json(SyncedKnowledgeBaseRead.model_validate(kb))
    except Exception as exc:
        handle_cli_error(exc)


@workspace_app.command("sync")
def sync_workspaces(kb_id: Annotated[str, typer.Option("--kb-id")]) -> None:
    try:
        with db_session() as db:
            workspaces = WorkspaceSyncService.sync_workspaces_for_knowledge_base(
                db,
                kb_id,
                get_saas_client(),
            )
            echo_json([SyncedWorkspaceRead.model_validate(item) for item in workspaces])
    except Exception as exc:
        handle_cli_error(exc)


@workspace_app.command("list")
def list_workspaces(kb_id: Annotated[str, typer.Option("--kb-id")]) -> None:
    try:
        with db_session() as db:
            workspaces = WorkspaceSyncService.list_local_workspaces(db, kb_id)
            echo_json([SyncedWorkspaceRead.model_validate(item) for item in workspaces])
    except Exception as exc:
        handle_cli_error(exc)


@paper_app.command("register")
def register_paper(
    kb_id: Annotated[str, typer.Option("--kb-id")],
    title: Annotated[str, typer.Option("--title")],
    abstract: Annotated[str | None, typer.Option("--abstract")] = None,
    year: Annotated[int | None, typer.Option("--year")] = None,
    doi: Annotated[str | None, typer.Option("--doi")] = None,
    url: Annotated[str | None, typer.Option("--url")] = None,
    authors: Annotated[str | None, typer.Option("--authors")] = None,
    keywords: Annotated[str | None, typer.Option("--keywords")] = None,
    raw_text: Annotated[str | None, typer.Option("--raw-text")] = None,
) -> None:
    try:
        with db_session() as db:
            paper = PaperService.register_paper(
                db,
                PaperCreate(
                    kb_id=kb_id,
                    title=title,
                    abstract=abstract,
                    year=year,
                    doi=doi,
                    url=url,
                    authors=split_csv(authors),
                    keywords=split_csv(keywords),
                    raw_text=raw_text,
                ),
            )
            echo_json(PaperRead.model_validate(paper))
    except Exception as exc:
        handle_cli_error(exc)


@paper_app.command("import-from-saas")
def import_paper_from_saas(paper_id: Annotated[str, typer.Option("--paper-id")]) -> None:
    try:
        with db_session() as db:
            paper = PaperService.import_paper_from_saas(db, paper_id, get_saas_client())
            echo_json(PaperRead.model_validate(paper))
    except Exception as exc:
        handle_cli_error(exc)


@paper_app.command("show")
def show_paper(paper_id: Annotated[str, typer.Option("--paper-id")]) -> None:
    try:
        with db_session() as db:
            echo_json(PaperRead.model_validate(PaperService.get_paper(db, paper_id)))
    except Exception as exc:
        handle_cli_error(exc)


@paper_app.command("parse")
def parse_paper(paper_id: Annotated[str, typer.Option("--paper-id")]) -> None:
    try:
        with db_session() as db:
            parsed = PaperParserService.parse_paper(db, paper_id)
            echo_json(
                {
                    "title": parsed.title,
                    "sections": parsed.sections,
                    "parse_quality_score": parsed.parse_quality_score,
                }
            )
    except Exception as exc:
        handle_cli_error(exc)


@paper_app.command("classify")
def classify_paper(
    paper_id: Annotated[str, typer.Option("--paper-id")],
    push_to_saas: Annotated[bool, typer.Option("--push-to-saas")] = False,
) -> None:
    try:
        with db_session() as db:
            result = WorkspaceClassificationService.classify_paper(
                db,
                paper_id,
                push_to_saas=push_to_saas,
                saas_client=get_saas_client(),
            )
            echo_json(result)
    except Exception as exc:
        handle_cli_error(exc)


@paper_app.command("extract")
def extract_paper(paper_id: Annotated[str, typer.Option("--paper-id")]) -> None:
    try:
        with db_session() as db:
            extraction = KnowledgeExtractionService.extract_from_paper(db, paper_id)
            echo_json(
                {
                    "id": str(extraction.id),
                    "paper_id": str(extraction.paper_id),
                    "status": extraction.status.value,
                    "confidence": extraction.confidence,
                    "extraction_json": extraction.extraction_json,
                }
            )
    except Exception as exc:
        handle_cli_error(exc)


@paper_app.command("process")
def process_paper(paper_id: Annotated[str, typer.Option("--paper-id")]) -> None:
    try:
        with db_session() as db:
            state = WorkflowService.run_parse_classify_extract(
                db,
                paper_id=paper_id,
                saas_client=get_saas_client(),
            )
            echo_json(state)
    except Exception as exc:
        handle_cli_error(exc)


@wiki_app.command("draft")
def draft_wiki_page(
    paper_id: Annotated[str, typer.Option("--paper-id")],
    workspace_id: Annotated[str, typer.Option("--workspace-id")],
    page_type: Annotated[WikiPageType, typer.Option("--page-type")] = WikiPageType.GENERAL,
) -> None:
    try:
        with db_session() as db:
            wiki_page = WikiPageService.create_wiki_draft(db, paper_id, workspace_id, page_type)
            echo_json(WikiPageRead.model_validate(wiki_page))
    except Exception as exc:
        handle_cli_error(exc)


@wiki_app.command("push-draft")
def push_wiki_draft(wiki_page_id: Annotated[str, typer.Option("--wiki-page-id")]) -> None:
    try:
        with db_session() as db:
            wiki_page = WikiPageService.push_draft_to_saas(db, wiki_page_id, get_saas_client())
            echo_json(WikiPageRead.model_validate(wiki_page))
    except Exception as exc:
        handle_cli_error(exc)


@wiki_app.command("sync-review")
def sync_wiki_review(wiki_page_id: Annotated[str, typer.Option("--wiki-page-id")]) -> None:
    try:
        with db_session() as db:
            wiki_page = WikiPageService.sync_review_decision(db, wiki_page_id, get_saas_client())
            echo_json(WikiPageRead.model_validate(wiki_page))
    except Exception as exc:
        handle_cli_error(exc)


@wiki_app.command("publish")
def publish_wiki_page(wiki_page_id: Annotated[str, typer.Option("--wiki-page-id")]) -> None:
    try:
        with db_session() as db:
            wiki_page = WikiPageService.publish_wiki_page(db, wiki_page_id, get_saas_client())
            echo_json(WikiPageRead.model_validate(wiki_page))
    except Exception as exc:
        handle_cli_error(exc)


@wiki_app.command("show")
def show_wiki_page(wiki_page_id: Annotated[str, typer.Option("--wiki-page-id")]) -> None:
    try:
        with db_session() as db:
            echo_json(WikiPageRead.model_validate(WikiPageService.get_wiki_page(db, wiki_page_id)))
    except Exception as exc:
        handle_cli_error(exc)


@wiki_app.command("search")
def search_wiki_pages(
    kb_id: Annotated[str, typer.Option("--kb-id")],
    query: Annotated[str | None, typer.Option("--query")] = None,
    workspace_id: Annotated[str | None, typer.Option("--workspace-id")] = None,
    page_type: Annotated[str | None, typer.Option("--page-type")] = None,
) -> None:
    try:
        with db_session() as db:
            pages = WikiPageService.search_wiki_pages(
                db,
                kb_id,
                query=query,
                external_workspace_id=workspace_id,
                page_type=page_type,
            )
            echo_json([WikiPageRead.model_validate(page) for page in pages])
    except Exception as exc:
        handle_cli_error(exc)


@run_app.command("paper-to-wiki")
def run_paper_to_wiki(
    kb_id: Annotated[str, typer.Option("--kb-id")],
    paper_id: Annotated[str, typer.Option("--paper-id")],
    push_draft: Annotated[bool, typer.Option("--push-draft/--no-push-draft")] = True,
) -> None:
    try:
        with db_session() as db:
            state: WorkflowState = WorkflowService.run_paper_to_wiki(
                db,
                external_kb_id=kb_id,
                paper_id=paper_id,
                saas_client=get_saas_client(),
                push_draft=push_draft,
            )
            echo_json(state)
    except Exception as exc:
        handle_cli_error(exc)


def main() -> None:
    app()


if __name__ == "__main__":
    main()
