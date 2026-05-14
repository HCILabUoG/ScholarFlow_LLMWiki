from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from llm_wiki.db.base import Base
from llm_wiki.models.enums import WikiPageStatus, WikiPageType, enum_column
from llm_wiki.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin
from llm_wiki.models.types import JSONType


class WikiPage(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "wiki_pages"

    external_wiki_page_id: Mapped[str | None] = mapped_column(String(128), index=True, nullable=True)
    external_kb_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    external_workspace_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    owner_id: Mapped[str | None] = mapped_column(String(128), index=True, nullable=True)
    organization_id: Mapped[str | None] = mapped_column(String(128), index=True, nullable=True)
    page_type: Mapped[WikiPageType] = mapped_column(
        enum_column(WikiPageType, "wiki_page_type"),
        nullable=False,
        default=WikiPageType.GENERAL,
        server_default=WikiPageType.GENERAL.value,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    source_paper_ids: Mapped[list] = mapped_column(JSONType, default=list, nullable=False)
    status: Mapped[WikiPageStatus] = mapped_column(
        enum_column(WikiPageStatus, "wiki_page_status"),
        nullable=False,
        default=WikiPageStatus.DRAFT,
        server_default=WikiPageStatus.DRAFT.value,
        index=True,
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
