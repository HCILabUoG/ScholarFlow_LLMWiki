from datetime import datetime

from sqlalchemy import DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from llm_wiki.db.base import Base
from llm_wiki.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin
from llm_wiki.models.types import JSONType


class SyncedProject(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "synced_projects"

    external_project_id: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    owner_id: Mapped[str | None] = mapped_column(String(128), index=True, nullable=True)
    organization_id: Mapped[str | None] = mapped_column(String(128), index=True, nullable=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    target: Mapped[str | None] = mapped_column(Text, nullable=True)
    project_type: Mapped[str | None] = mapped_column(String(80), nullable=True)
    linked_knowledge_bases: Mapped[list] = mapped_column(JSONType, default=list, nullable=False)
    selected_workspaces: Mapped[list] = mapped_column(JSONType, default=list, nullable=False)
    retrieval_scope: Mapped[dict] = mapped_column(JSONType, default=dict, nullable=False)
    status: Mapped[str] = mapped_column(String(64), nullable=False, default="active")
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
