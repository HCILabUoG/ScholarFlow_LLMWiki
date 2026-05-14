import re
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy.orm import Session

from llm_wiki.models.enums import PaperStatus
from llm_wiki.schemas.paper import PaperUpdate
from llm_wiki.services.paper_service import PaperService

SECTION_PATTERN = re.compile(
    r"^\s*(abstract|introduction|background|methods?|methodology|approach|results?|findings|discussion|limitations?|future work|conclusion|references)\s*$",
    re.IGNORECASE | re.MULTILINE,
)


@dataclass
class ParsedPaper:
    title: str | None
    authors: list[str] = field(default_factory=list)
    year: int | None = None
    abstract: str | None = None
    raw_text: str | None = None
    sections: dict[str, str] = field(default_factory=dict)
    references: list[str] = field(default_factory=list)
    parse_quality_score: float = 0.0


class PaperParserService:
    @staticmethod
    def parse_paper(db: Session, paper_id: str) -> ParsedPaper:
        paper = PaperService.get_paper(db, paper_id)
        paper.status = PaperStatus.PARSING
        db.add(paper)
        db.commit()

        parsed = PaperParserService.parse_raw_text(
            raw_text=paper.raw_text or paper.abstract or "",
            metadata={
                "title": paper.title,
                "authors": paper.authors,
                "year": paper.year,
                "abstract": paper.abstract,
            },
        )
        PaperService.update_paper(
            db,
            paper.id,
            PaperUpdate(
                raw_text=parsed.raw_text,
                abstract=parsed.abstract,
                parsed_sections=parsed.sections,
                status=PaperStatus.PARSED,
                parse_quality_score=parsed.parse_quality_score,
            ),
        )
        return parsed

    @staticmethod
    def parse_raw_text(raw_text: str, metadata: dict[str, Any] | None = None) -> ParsedPaper:
        metadata = metadata or {}
        text = raw_text.strip()
        sections = PaperParserService._detect_sections(text)
        abstract = metadata.get("abstract") or sections.get("abstract")
        if abstract is None and text:
            abstract = PaperParserService._first_paragraph(text)
        title = metadata.get("title") or PaperParserService._infer_title(text)
        references = PaperParserService._extract_references(sections.get("references", ""))
        quality = PaperParserService._score_parse(text, sections, abstract, title)
        return ParsedPaper(
            title=title,
            authors=list(metadata.get("authors") or []),
            year=metadata.get("year"),
            abstract=abstract,
            raw_text=text or abstract,
            sections=sections,
            references=references,
            parse_quality_score=quality,
        )

    @staticmethod
    def parse_pdf_if_supported(_: bytes, metadata: dict[str, Any] | None = None) -> ParsedPaper:
        return PaperParserService.parse_raw_text("", metadata=metadata)

    @staticmethod
    def _detect_sections(text: str) -> dict[str, str]:
        if not text:
            return {}
        matches = list(SECTION_PATTERN.finditer(text))
        if not matches:
            return {"body": text}
        sections: dict[str, str] = {}
        for index, match in enumerate(matches):
            name = match.group(1).lower().replace(" ", "_")
            start = match.end()
            end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
            content = text[start:end].strip()
            if content:
                sections[name] = content
        return sections or {"body": text}

    @staticmethod
    def _first_paragraph(text: str) -> str | None:
        for part in re.split(r"\n\s*\n", text):
            stripped = part.strip()
            if stripped:
                return stripped[:1200]
        return None

    @staticmethod
    def _infer_title(text: str) -> str | None:
        for line in text.splitlines():
            stripped = line.strip()
            if stripped and not SECTION_PATTERN.match(stripped):
                return stripped[:500]
        return None

    @staticmethod
    def _extract_references(reference_text: str) -> list[str]:
        if not reference_text:
            return []
        return [line.strip() for line in reference_text.splitlines() if line.strip()][:50]

    @staticmethod
    def _score_parse(
        text: str,
        sections: dict[str, str],
        abstract: str | None,
        title: str | None,
    ) -> float:
        score = 0.1
        if title:
            score += 0.15
        if abstract:
            score += 0.2
        if text:
            score += min(len(text) / 4000, 0.25)
        score += min(len(sections) * 0.08, 0.3)
        return round(min(score, 1.0), 3)
