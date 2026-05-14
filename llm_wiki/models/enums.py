from enum import StrEnum
from typing import TypeVar

from sqlalchemy import Enum as SQLAlchemyEnum

EnumT = TypeVar("EnumT", bound=StrEnum)


def enum_values(enum_cls: type[EnumT]) -> list[str]:
    return [item.value for item in enum_cls]


def enum_column(enum_cls: type[EnumT], name: str) -> SQLAlchemyEnum:
    return SQLAlchemyEnum(
        enum_cls,
        values_callable=enum_values,
        name=name,
        native_enum=False,
        create_constraint=True,
        validate_strings=True,
    )


class WorkspaceType(StrEnum):
    THEORY = "theory"
    EXISTING_STUDY = "existing_study"
    FRONTIER_UPDATE = "frontier_update"
    METHOD = "method"
    RESEARCH_GAP = "research_gap"
    CUSTOM = "custom"


class PaperStatus(StrEnum):
    REGISTERED = "registered"
    UPLOADED = "uploaded"
    PARSING = "parsing"
    PARSED = "parsed"
    EXTRACTION_PENDING = "extraction_pending"
    EXTRACTED = "extracted"
    WIKI_DRAFT_GENERATED = "wiki_draft_generated"
    REVIEWED = "reviewed"
    INDEXED = "indexed"
    FAILED = "failed"


class SourceType(StrEnum):
    MANUAL = "manual"
    PDF_UPLOAD = "pdf_upload"
    DOI = "doi"
    ARXIV = "arxiv"
    URL = "url"
    BIBTEX = "bibtex"
    SAAS = "saas"


class AssignmentType(StrEnum):
    MANUAL = "manual"
    AGENT_SUGGESTED = "agent_suggested"
    AGENT_CONFIRMED = "agent_confirmed"
    SAAS_CONFIRMED = "saas_confirmed"


class ExtractionStatus(StrEnum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    NEEDS_REVIEW = "needs_review"


class WikiPageType(StrEnum):
    CONCEPT = "concept"
    THEORY = "theory"
    METHOD = "method"
    STUDY = "study"
    FRONTIER_UPDATE = "frontier_update"
    RESEARCH_GAP = "research_gap"
    GENERAL = "general"


class WikiPageStatus(StrEnum):
    DRAFT = "draft"
    PUSHED_TO_SAAS = "pushed_to_saas"
    REVIEWED = "reviewed"
    PUBLISHED = "published"
    ARCHIVED = "archived"
    FAILED = "failed"
