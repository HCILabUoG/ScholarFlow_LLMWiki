from datetime import datetime

from sqlalchemy import DateTime, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from llm_wiki.db.base import Base
from llm_wiki.models.enums import WorkspaceType, enum_column
from llm_wiki.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class SyncedWorkspace(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "synced_workspaces"
    __table_args__ = (
        UniqueConstraint(
            "external_workspace_id",
            "external_kb_id",
            name="uq_synced_workspaces_external_workspace_id_external_kb_id",
        ),
    )

    external_workspace_id: Mapped[str] = mapped_column(String(128), index=True)
    external_kb_id: Mapped[str] = mapped_column(String(128), index=True)
    owner_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    organization_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    type: Mapped[WorkspaceType] = mapped_column(
        enum_column(WorkspaceType, "workspace_type"),
        nullable=False,
        default=WorkspaceType.CUSTOM,
        server_default=WorkspaceType.CUSTOM.value,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(64), nullable=False, default="active")
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
