"""llm wiki foundation

Revision ID: 202605140001
Revises:
Create Date: 2026-05-14
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "202605140001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

json_type = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql")

workspace_type = sa.Enum(
    "theory",
    "existing_study",
    "frontier_update",
    "method",
    "research_gap",
    "custom",
    name="workspace_type",
    native_enum=False,
    create_constraint=True,
)
source_type = sa.Enum(
    "manual",
    "pdf_upload",
    "doi",
    "arxiv",
    "url",
    "bibtex",
    "saas",
    name="source_type",
    native_enum=False,
    create_constraint=True,
)
paper_status = sa.Enum(
    "registered",
    "uploaded",
    "parsing",
    "parsed",
    "extraction_pending",
    "extracted",
    "wiki_draft_generated",
    "reviewed",
    "indexed",
    "failed",
    name="paper_status",
    native_enum=False,
    create_constraint=True,
)
assignment_type = sa.Enum(
    "manual",
    "agent_suggested",
    "agent_confirmed",
    "saas_confirmed",
    name="assignment_type",
    native_enum=False,
    create_constraint=True,
)
extraction_status = sa.Enum(
    "pending",
    "completed",
    "failed",
    "needs_review",
    name="extraction_status",
    native_enum=False,
    create_constraint=True,
)
wiki_page_type = sa.Enum(
    "concept",
    "theory",
    "method",
    "study",
    "frontier_update",
    "research_gap",
    "general",
    name="wiki_page_type",
    native_enum=False,
    create_constraint=True,
)
wiki_page_status = sa.Enum(
    "draft",
    "pushed_to_saas",
    "reviewed",
    "published",
    "archived",
    "failed",
    name="wiki_page_status",
    native_enum=False,
    create_constraint=True,
)


def timestamps() -> list[sa.Column]:
    return [
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    ]


def upgrade() -> None:
    op.create_table(
        "synced_knowledge_bases",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("external_kb_id", sa.String(length=128), nullable=False),
        sa.Column("owner_id", sa.String(length=128), nullable=True),
        sa.Column("organization_id", sa.String(length=128), nullable=True),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("research_scope", json_type, nullable=False),
        sa.Column("status", sa.String(length=64), nullable=False),
        sa.Column("last_synced_at", sa.DateTime(timezone=True), nullable=True),
        *timestamps(),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("external_kb_id"),
    )
    op.create_index("ix_synced_knowledge_bases_external_kb_id", "synced_knowledge_bases", ["external_kb_id"])
    op.create_index("ix_synced_knowledge_bases_owner_id", "synced_knowledge_bases", ["owner_id"])
    op.create_index("ix_synced_knowledge_bases_organization_id", "synced_knowledge_bases", ["organization_id"])

    op.create_table(
        "synced_workspaces",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("external_workspace_id", sa.String(length=128), nullable=False),
        sa.Column("external_kb_id", sa.String(length=128), nullable=False),
        sa.Column("owner_id", sa.String(length=128), nullable=True),
        sa.Column("organization_id", sa.String(length=128), nullable=True),
        sa.Column("type", workspace_type, server_default="custom", nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=64), nullable=False),
        sa.Column("last_synced_at", sa.DateTime(timezone=True), nullable=True),
        *timestamps(),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "external_workspace_id",
            "external_kb_id",
            name="uq_synced_workspaces_external_workspace_id_external_kb_id",
        ),
    )
    op.create_index("ix_synced_workspaces_external_workspace_id", "synced_workspaces", ["external_workspace_id"])
    op.create_index("ix_synced_workspaces_external_kb_id", "synced_workspaces", ["external_kb_id"])

    op.create_table(
        "synced_projects",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("external_project_id", sa.String(length=128), nullable=False),
        sa.Column("owner_id", sa.String(length=128), nullable=True),
        sa.Column("organization_id", sa.String(length=128), nullable=True),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("target", sa.Text(), nullable=True),
        sa.Column("project_type", sa.String(length=80), nullable=True),
        sa.Column("linked_knowledge_bases", json_type, nullable=False),
        sa.Column("selected_workspaces", json_type, nullable=False),
        sa.Column("retrieval_scope", json_type, nullable=False),
        sa.Column("status", sa.String(length=64), nullable=False),
        sa.Column("last_synced_at", sa.DateTime(timezone=True), nullable=True),
        *timestamps(),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("external_project_id"),
    )
    op.create_index("ix_synced_projects_external_project_id", "synced_projects", ["external_project_id"])
    op.create_index("ix_synced_projects_owner_id", "synced_projects", ["owner_id"])
    op.create_index("ix_synced_projects_organization_id", "synced_projects", ["organization_id"])

    op.create_table(
        "papers",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("external_paper_id", sa.String(length=128), nullable=True),
        sa.Column("external_kb_id", sa.String(length=128), nullable=False),
        sa.Column("owner_id", sa.String(length=128), nullable=True),
        sa.Column("organization_id", sa.String(length=128), nullable=True),
        sa.Column("title", sa.String(length=500), nullable=False),
        sa.Column("authors", json_type, nullable=False),
        sa.Column("year", sa.Integer(), nullable=True),
        sa.Column("venue", sa.String(length=255), nullable=True),
        sa.Column("doi", sa.String(length=255), nullable=True),
        sa.Column("url", sa.Text(), nullable=True),
        sa.Column("abstract", sa.Text(), nullable=True),
        sa.Column("keywords", json_type, nullable=False),
        sa.Column("source_type", source_type, server_default="manual", nullable=False),
        sa.Column("source_uri", sa.Text(), nullable=True),
        sa.Column("raw_text", sa.Text(), nullable=True),
        sa.Column("parsed_sections", json_type, nullable=False),
        sa.Column("status", paper_status, server_default="registered", nullable=False),
        sa.Column("parse_quality_score", sa.Float(), nullable=True),
        *timestamps(),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_papers_external_paper_id", "papers", ["external_paper_id"])
    op.create_index("ix_papers_external_kb_id", "papers", ["external_kb_id"])
    op.create_index("ix_papers_owner_id", "papers", ["owner_id"])
    op.create_index("ix_papers_organization_id", "papers", ["organization_id"])
    op.create_index("ix_papers_status", "papers", ["status"])

    op.create_table(
        "paper_workspace_assignments",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("paper_id", sa.Uuid(), nullable=False),
        sa.Column("external_workspace_id", sa.String(length=128), nullable=False),
        sa.Column("assignment_type", assignment_type, server_default="agent_suggested", nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("rationale", sa.Text(), nullable=True),
        sa.Column("assigned_by", sa.String(length=80), nullable=False),
        *timestamps(),
        sa.ForeignKeyConstraint(["paper_id"], ["papers.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "paper_id",
            "external_workspace_id",
            name="uq_paper_workspace_assignments_paper_id_external_workspace_id",
        ),
    )
    op.create_index("ix_paper_workspace_assignments_paper_id", "paper_workspace_assignments", ["paper_id"])
    op.create_index(
        "ix_paper_workspace_assignments_external_workspace_id",
        "paper_workspace_assignments",
        ["external_workspace_id"],
    )

    op.create_table(
        "paper_extractions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("paper_id", sa.Uuid(), nullable=False),
        sa.Column("external_kb_id", sa.String(length=128), nullable=False),
        sa.Column("extraction_json", json_type, nullable=False),
        sa.Column("extraction_model", sa.String(length=120), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("status", extraction_status, server_default="pending", nullable=False),
        *timestamps(),
        sa.ForeignKeyConstraint(["paper_id"], ["papers.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_paper_extractions_paper_id", "paper_extractions", ["paper_id"])
    op.create_index("ix_paper_extractions_external_kb_id", "paper_extractions", ["external_kb_id"])

    op.create_table(
        "wiki_pages",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("external_wiki_page_id", sa.String(length=128), nullable=True),
        sa.Column("external_kb_id", sa.String(length=128), nullable=False),
        sa.Column("external_workspace_id", sa.String(length=128), nullable=False),
        sa.Column("owner_id", sa.String(length=128), nullable=True),
        sa.Column("organization_id", sa.String(length=128), nullable=True),
        sa.Column("page_type", wiki_page_type, server_default="general", nullable=False),
        sa.Column("title", sa.String(length=500), nullable=False),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("source_paper_ids", json_type, nullable=False),
        sa.Column("status", wiki_page_status, server_default="draft", nullable=False),
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_synced_at", sa.DateTime(timezone=True), nullable=True),
        *timestamps(),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_wiki_pages_external_wiki_page_id", "wiki_pages", ["external_wiki_page_id"])
    op.create_index("ix_wiki_pages_external_kb_id", "wiki_pages", ["external_kb_id"])
    op.create_index("ix_wiki_pages_external_workspace_id", "wiki_pages", ["external_workspace_id"])
    op.create_index("ix_wiki_pages_owner_id", "wiki_pages", ["owner_id"])
    op.create_index("ix_wiki_pages_organization_id", "wiki_pages", ["organization_id"])
    op.create_index("ix_wiki_pages_status", "wiki_pages", ["status"])
    op.create_index("ix_wiki_pages_page_type", "wiki_pages", ["page_type"])

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("action", sa.String(length=120), nullable=False),
        sa.Column("resource_type", sa.String(length=80), nullable=False),
        sa.Column("resource_id", sa.String(length=128), nullable=True),
        sa.Column("actor", sa.String(length=120), nullable=False),
        sa.Column("details", json_type, nullable=False),
        *timestamps(),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_audit_logs_action", "audit_logs", ["action"])
    op.create_index("ix_audit_logs_resource_type", "audit_logs", ["resource_type"])
    op.create_index("ix_audit_logs_resource_id", "audit_logs", ["resource_id"])


def downgrade() -> None:
    op.drop_index("ix_audit_logs_resource_id", table_name="audit_logs")
    op.drop_index("ix_audit_logs_resource_type", table_name="audit_logs")
    op.drop_index("ix_audit_logs_action", table_name="audit_logs")
    op.drop_table("audit_logs")

    op.drop_index("ix_wiki_pages_page_type", table_name="wiki_pages")
    op.drop_index("ix_wiki_pages_status", table_name="wiki_pages")
    op.drop_index("ix_wiki_pages_organization_id", table_name="wiki_pages")
    op.drop_index("ix_wiki_pages_owner_id", table_name="wiki_pages")
    op.drop_index("ix_wiki_pages_external_workspace_id", table_name="wiki_pages")
    op.drop_index("ix_wiki_pages_external_kb_id", table_name="wiki_pages")
    op.drop_index("ix_wiki_pages_external_wiki_page_id", table_name="wiki_pages")
    op.drop_table("wiki_pages")

    op.drop_index("ix_paper_extractions_external_kb_id", table_name="paper_extractions")
    op.drop_index("ix_paper_extractions_paper_id", table_name="paper_extractions")
    op.drop_table("paper_extractions")

    op.drop_index(
        "ix_paper_workspace_assignments_external_workspace_id",
        table_name="paper_workspace_assignments",
    )
    op.drop_index("ix_paper_workspace_assignments_paper_id", table_name="paper_workspace_assignments")
    op.drop_table("paper_workspace_assignments")

    op.drop_index("ix_papers_status", table_name="papers")
    op.drop_index("ix_papers_organization_id", table_name="papers")
    op.drop_index("ix_papers_owner_id", table_name="papers")
    op.drop_index("ix_papers_external_kb_id", table_name="papers")
    op.drop_index("ix_papers_external_paper_id", table_name="papers")
    op.drop_table("papers")

    op.drop_index("ix_synced_projects_organization_id", table_name="synced_projects")
    op.drop_index("ix_synced_projects_owner_id", table_name="synced_projects")
    op.drop_index("ix_synced_projects_external_project_id", table_name="synced_projects")
    op.drop_table("synced_projects")

    op.drop_index("ix_synced_workspaces_external_kb_id", table_name="synced_workspaces")
    op.drop_index("ix_synced_workspaces_external_workspace_id", table_name="synced_workspaces")
    op.drop_table("synced_workspaces")

    op.drop_index("ix_synced_knowledge_bases_organization_id", table_name="synced_knowledge_bases")
    op.drop_index("ix_synced_knowledge_bases_owner_id", table_name="synced_knowledge_bases")
    op.drop_index("ix_synced_knowledge_bases_external_kb_id", table_name="synced_knowledge_bases")
    op.drop_table("synced_knowledge_bases")
