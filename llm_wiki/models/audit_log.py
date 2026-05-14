from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from llm_wiki.db.base import Base
from llm_wiki.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin
from llm_wiki.models.types import JSONType


class AuditLog(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "audit_logs"

    action: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
    resource_type: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    resource_id: Mapped[str | None] = mapped_column(String(128), index=True, nullable=True)
    actor: Mapped[str] = mapped_column(String(120), nullable=False, default="llm_wiki")
    details: Mapped[dict] = mapped_column(JSONType, default=dict, nullable=False)
