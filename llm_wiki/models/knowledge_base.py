from datetime import datetime

from sqlalchemy import DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from llm_wiki.db.base import Base
from llm_wiki.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin
from llm_wiki.models.types import JSONType


class SyncedKnowledgeBase(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "synced_knowledge_bases"

    external_kb_id: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    owner_id: Mapped[str | None] = mapped_column(String(128), index=True, nullable=True)
    organization_id: Mapped[str | None] = mapped_column(String(128), index=True, nullable=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    research_scope: Mapped[dict] = mapped_column(JSONType, default=dict, nullable=False)
    status: Mapped[str] = mapped_column(String(64), nullable=False, default="active")
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
