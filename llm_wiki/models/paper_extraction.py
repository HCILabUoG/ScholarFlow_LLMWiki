import uuid

from sqlalchemy import Float, ForeignKey, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from llm_wiki.db.base import Base
from llm_wiki.models.enums import ExtractionStatus, enum_column
from llm_wiki.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin
from llm_wiki.models.types import JSONType


class PaperExtraction(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "paper_extractions"

    paper_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("papers.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    external_kb_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    extraction_json: Mapped[dict] = mapped_column(JSONType, default=dict, nullable=False)
    extraction_model: Mapped[str] = mapped_column(String(120), nullable=False, default="rule_based_v1")
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    status: Mapped[ExtractionStatus] = mapped_column(
        enum_column(ExtractionStatus, "extraction_status"),
        nullable=False,
        default=ExtractionStatus.PENDING,
        server_default=ExtractionStatus.PENDING.value,
    )
