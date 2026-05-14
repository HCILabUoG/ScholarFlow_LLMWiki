import json

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from typer.testing import CliRunner

import llm_wiki.cli as cli
import llm_wiki.models  # noqa: F401
from llm_wiki.db.base import Base


def patch_cli_db(monkeypatch):
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    TestingSessionLocal = sessionmaker(autoflush=False, bind=engine, expire_on_commit=False)
    monkeypatch.setattr(cli, "SessionLocal", TestingSessionLocal)
    monkeypatch.setattr(cli, "init_db", lambda: Base.metadata.create_all(engine))


def decode(result):
    assert result.exit_code == 0, result.output
    return json.loads(result.output)


def test_cli_core_commands(monkeypatch) -> None:
    patch_cli_db(monkeypatch)
    runner = CliRunner()

    kb = decode(runner.invoke(cli.app, ["kb", "sync", "--kb-id", "kb_001"]))
    workspaces = decode(runner.invoke(cli.app, ["workspace", "sync", "--kb-id", "kb_001"]))
    paper = decode(
        runner.invoke(
            cli.app,
            [
                "paper",
                "register",
                "--kb-id",
                "kb_001",
                "--title",
                "Method Study",
                "--abstract",
                "This study uses a method with survey participants.",
                "--year",
                "2025",
            ],
        )
    )
    parsed = decode(runner.invoke(cli.app, ["paper", "parse", "--paper-id", paper["id"]]))
    classified = decode(runner.invoke(cli.app, ["paper", "classify", "--paper-id", paper["id"]]))
    extracted = decode(runner.invoke(cli.app, ["paper", "extract", "--paper-id", paper["id"]]))
    draft = decode(
        runner.invoke(
            cli.app,
            [
                "wiki",
                "draft",
                "--paper-id",
                paper["id"],
                "--workspace-id",
                classified["suggestions"][0]["external_workspace_id"],
                "--page-type",
                "study",
            ],
        )
    )
    reviewed = decode(runner.invoke(cli.app, ["wiki", "sync-review", "--wiki-page-id", draft["id"]]))
    published = decode(runner.invoke(cli.app, ["wiki", "publish", "--wiki-page-id", draft["id"]]))
    search = decode(runner.invoke(cli.app, ["wiki", "search", "--kb-id", "kb_001", "--query", "method"]))

    assert kb["external_kb_id"] == "kb_001"
    assert len(workspaces) == 5
    assert parsed["parse_quality_score"] > 0
    assert extracted["status"] == "completed"
    assert reviewed["status"] == "reviewed"
    assert published["status"] == "published"
    assert len(search) == 1


def test_cli_run_paper_to_wiki(monkeypatch) -> None:
    patch_cli_db(monkeypatch)
    runner = CliRunner()

    decode(runner.invoke(cli.app, ["kb", "sync", "--kb-id", "kb_001"]))
    paper = decode(
        runner.invoke(
            cli.app,
            [
                "paper",
                "import-from-saas",
                "--paper-id",
                "paper_saas_001",
            ],
        )
    )
    state = decode(
        runner.invoke(
            cli.app,
            ["run", "paper-to-wiki", "--kb-id", "kb_001", "--paper-id", paper["id"]],
        )
    )

    assert state["errors"] == []
    assert state["wiki_page_id"]
    assert state["review_status"] == "pending"
