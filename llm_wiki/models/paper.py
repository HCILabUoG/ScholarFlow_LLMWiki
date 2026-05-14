from __future__ import annotations

import uuid

from sqlalchemy import Float, ForeignKey, Integer, String, Text, Uuid, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from llm_wiki.db.base import Base
from llm_wiki.models.enums import AssignmentType, PaperStatus, SourceType, enum_column
from llm_wiki.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin
from llm_wiki.models.types import JSONType


class Paper(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "papers"

    external_paper_id: Mapped[str | None] = mapped_column(String(128), index=True, nullable=True)
    external_kb_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    owner_id: Mapped[str | None] = mapped_column(String(128), index=True, nullable=True)
    organization_id: Mapped[str | None] = mapped_column(String(128), index=True, nullable=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    authors: Mapped[list] = mapped_column(JSONType, default=list, nullable=False)
    year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    venue: Mapped[str | None] = mapped_column(String(255), nullable=True)
    doi: Mapped[str | None] = mapped_column(String(255), nullable=True)
    url: Mapped[str | None] = mapped_column(Text, nullable=True)
    abstract: Mapped[str | None] = mapped_column(Text, nullable=True)
    keywords: Mapped[list] = mapped_column(JSONType, default=list, nullable=False)
    source_type: Mapped[SourceType] = mapped_column(
        enum_column(SourceType, "source_type"),
        nullable=False,
        default=SourceType.MANUAL,
        server_default=SourceType.MANUAL.value,
    )
    source_uri: Mapped[str | None] = mapped_column(Text, nullable=True)
    raw_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    parsed_sections: Mapped[dict] = mapped_column(JSONType, default=dict, nullable=False)
    status: Mapped[PaperStatus] = mapped_column(
        enum_column(PaperStatus, "paper_status"),
        nullable=False,
        default=PaperStatus.REGISTERED,
        server_default=PaperStatus.REGISTERED.value,
        index=True,
    )
    parse_quality_score: Mapped[float | None] = mapped_column(Float, nullable=True)

    assignments: Mapped[list[PaperWorkspaceAssignment]] = relationship(
        back_populates="paper",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class PaperWorkspaceAssignment(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "paper_workspace_assignments"
    __table_args__ = (
        UniqueConstraint(
            "paper_id",
            "external_workspace_id",
            name="uq_paper_workspace_assignments_paper_id_external_workspace_id",
        ),
    )

    paper_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("papers.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    external_workspace_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    assignment_type: Mapped[AssignmentType] = mapped_column(
        enum_column(AssignmentType, "assignment_type"),
        nullable=False,
        default=AssignmentType.AGENT_SUGGESTED,
        server_default=AssignmentType.AGENT_SUGGESTED.value,
    )
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    rationale: Mapped[str | None] = mapped_column(Text, nullable=True)
    assigned_by: Mapped[str] = mapped_column(String(80), nullable=False, default="llm_wiki")

    paper: Mapped[Paper] = relationship(back_populates="assignments")
