from typing import Any
from uuid import UUID

from llm_wiki.models.enums import ExtractionStatus
from llm_wiki.schemas.common import APIModel, ReadModel


class ExtractionPayload(APIModel):
    summary: str
    research_questions: list[str]
    theories: list[str]
    methods: list[str]
    findings: list[str]
    limitations: list[str]
    research_gaps: list[str]
    keywords: list[str]


class PaperExtractionRead(ReadModel):
    paper_id: UUID
    external_kb_id: str
    extraction_json: dict[str, Any]
    extraction_model: str
    confidence: float
    status: ExtractionStatus
