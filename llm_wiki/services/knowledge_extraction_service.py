import re
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from llm_wiki.models import PaperExtraction
from llm_wiki.models.enums import ExtractionStatus, PaperStatus
from llm_wiki.services.audit_service import AuditService
from llm_wiki.services.paper_service import PaperService


class KnowledgeExtractionService:
    @staticmethod
    def extract_from_paper(db: Session, paper_id: str) -> PaperExtraction:
        paper = PaperService.get_paper(db, paper_id)
        try:
            extraction = KnowledgeExtractionService._extract_json(paper)
            stored = KnowledgeExtractionService.store_extraction_result(
                db,
                paper.id,
                paper.external_kb_id,
                extraction,
                confidence=KnowledgeExtractionService._confidence(extraction),
                status=ExtractionStatus.COMPLETED,
            )
            paper.status = PaperStatus.EXTRACTED
            db.add(paper)
            AuditService.record(
                db,
                action="paper.extracted",
                resource_type="paper",
                resource_id=str(paper.id),
                details={"external_kb_id": paper.external_kb_id},
            )
            db.commit()
            db.refresh(stored)
            return stored
        except Exception:
            failed = KnowledgeExtractionService.store_extraction_result(
                db,
                paper.id,
                paper.external_kb_id,
                KnowledgeExtractionService.empty_extraction("Extraction failed."),
                confidence=0.0,
                status=ExtractionStatus.FAILED,
            )
            paper.status = PaperStatus.FAILED
            db.add(paper)
            db.commit()
            raise

    @staticmethod
    def store_extraction_result(
        db: Session,
        paper_id,
        external_kb_id: str,
        extraction_json: dict[str, Any],
        *,
        extraction_model: str = "rule_based_v1",
        confidence: float = 0.5,
        status: ExtractionStatus = ExtractionStatus.COMPLETED,
    ) -> PaperExtraction:
        extraction = PaperExtraction(
            paper_id=paper_id,
            external_kb_id=external_kb_id,
            extraction_json=extraction_json,
            extraction_model=extraction_model,
            confidence=confidence,
            status=status,
        )
        db.add(extraction)
        db.flush()
        return extraction

    @staticmethod
    def latest_for_paper(db: Session, paper_id) -> PaperExtraction | None:
        return db.scalars(
            select(PaperExtraction)
            .where(PaperExtraction.paper_id == paper_id)
            .order_by(PaperExtraction.created_at.desc())
        ).first()

    @staticmethod
    def empty_extraction(summary: str = "") -> dict[str, Any]:
        return {
            "summary": summary,
            "research_questions": [],
            "theories": [],
            "methods": [],
            "findings": [],
            "limitations": [],
            "research_gaps": [],
            "keywords": [],
        }

    @staticmethod
    def _extract_json(paper) -> dict[str, Any]:
        text = " ".join(
            part for part in [paper.abstract or "", paper.raw_text or ""] if part
        )
        sections = paper.parsed_sections or {}
        summary = (paper.abstract or KnowledgeExtractionService._first_sentences(text, 2) or paper.title).strip()
        return {
            "summary": summary,
            "research_questions": KnowledgeExtractionService._sentences_matching(text, ("?", "research question")),
            "theories": KnowledgeExtractionService._phrases_from_terms(
                text,
                ("theory", "framework", "model"),
            ),
            "methods": KnowledgeExtractionService._extract_methods(text, sections),
            "findings": KnowledgeExtractionService._sentences_matching(
                text,
                ("finding", "findings", "results", "show", "demonstrate", "suggest"),
            ),
            "limitations": KnowledgeExtractionService._sentences_matching(
                text,
                ("limitation", "limited by", "constraint"),
            ),
            "research_gaps": KnowledgeExtractionService._sentences_matching(
                text,
                ("future work", "gap", "research gap", "open question"),
            ),
            "keywords": sorted(set(paper.keywords or [])),
        }

    @staticmethod
    def _sentences(text: str) -> list[str]:
        return [sentence.strip() for sentence in re.split(r"(?<=[.!?])\s+", text) if sentence.strip()]

    @staticmethod
    def _first_sentences(text: str, count: int) -> str:
        return " ".join(KnowledgeExtractionService._sentences(text)[:count])

    @staticmethod
    def _sentences_matching(text: str, terms: tuple[str, ...]) -> list[str]:
        matches: list[str] = []
        for sentence in KnowledgeExtractionService._sentences(text):
            lower = sentence.lower()
            if any(term in lower for term in terms):
                matches.append(sentence[:500])
        return matches[:8]

    @staticmethod
    def _phrases_from_terms(text: str, terms: tuple[str, ...]) -> list[str]:
        return KnowledgeExtractionService._sentences_matching(text, terms)[:5]

    @staticmethod
    def _extract_methods(text: str, sections: dict[str, str]) -> list[str]:
        for key in ("method", "methods", "methodology", "approach"):
            if key in sections:
                return KnowledgeExtractionService._sentences(sections[key])[:6]
        return KnowledgeExtractionService._sentences_matching(
            text,
            ("method", "methodology", "protocol", "analysis", "approach"),
        )

    @staticmethod
    def _confidence(extraction: dict[str, Any]) -> float:
        populated = sum(1 for value in extraction.values() if value)
        return round(min(0.25 + populated * 0.08, 0.9), 3)
