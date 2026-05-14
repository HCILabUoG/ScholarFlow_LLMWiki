from datetime import UTC, datetime

from sqlalchemy.orm import Session

from llm_wiki.integrations.saas_client import SaaSClient
from llm_wiki.models import SyncedWorkspace
from llm_wiki.models.enums import AssignmentType, WorkspaceType
from llm_wiki.schemas.classification import (
    WorkspaceClassificationResult,
    WorkspaceClassificationSuggestion,
)
from llm_wiki.services.paper_service import PaperService
from llm_wiki.services.workspace_sync_service import WorkspaceSyncService


class WorkspaceClassificationService:
    TYPE_TERMS = {
        WorkspaceType.THEORY: ("theory", "framework", "model"),
        WorkspaceType.EXISTING_STUDY: (
            "study",
            "experiment",
            "participants",
            "survey",
            "interview",
            "empirical",
        ),
        WorkspaceType.METHOD: ("method", "methodology", "protocol", "analysis", "approach"),
        WorkspaceType.RESEARCH_GAP: ("future work", "gap", "limitation", "limitations"),
    }

    @staticmethod
    def classify_paper(
        db: Session,
        paper_id: str,
        *,
        push_to_saas: bool = False,
        saas_client: SaaSClient | None = None,
    ) -> WorkspaceClassificationResult:
        paper = PaperService.get_paper(db, paper_id)
        workspaces = WorkspaceSyncService.list_local_workspaces(db, paper.external_kb_id)
        suggestions = WorkspaceClassificationService._suggest(paper, workspaces)
        assignments = [
            PaperService.assign_paper_to_workspace(
                db,
                paper.id,
                suggestion.external_workspace_id,
                assignment_type=AssignmentType.AGENT_SUGGESTED,
                confidence=suggestion.confidence,
                rationale=suggestion.rationale,
                assigned_by="llm_wiki_classifier",
            )
            for suggestion in suggestions
        ]
        result = WorkspaceClassificationResult(
            paper_id=str(paper.id),
            suggestions=suggestions,
            assignments=assignments,
        )
        if push_to_saas and saas_client is not None:
            WorkspaceClassificationService.push_suggestions_to_saas(
                paper.external_paper_id or str(paper.id),
                result,
                saas_client,
            )
        return result

    @staticmethod
    def assign_paper_to_workspace(
        db: Session,
        paper_id: str,
        external_workspace_id: str,
        *,
        confidence: float = 1.0,
        rationale: str = "Manual workspace assignment.",
    ):
        return PaperService.assign_paper_to_workspace(
            db,
            paper_id,
            external_workspace_id,
            assignment_type=AssignmentType.MANUAL,
            confidence=confidence,
            rationale=rationale,
            assigned_by="manual",
        )

    @staticmethod
    def push_suggestions_to_saas(
        external_or_local_paper_id: str,
        result: WorkspaceClassificationResult,
        saas_client: SaaSClient,
    ) -> dict:
        return saas_client.push_workspace_classification_suggestions(
            external_or_local_paper_id,
            [suggestion.model_dump() for suggestion in result.suggestions],
        )

    @staticmethod
    def _suggest(paper, workspaces: list[SyncedWorkspace]) -> list[WorkspaceClassificationSuggestion]:
        text = " ".join(
            part
            for part in [
                paper.title,
                paper.abstract or "",
                " ".join(paper.keywords or []),
                paper.raw_text or "",
            ]
            if part
        ).lower()
        current_year = datetime.now(UTC).year
        ranked: list[WorkspaceClassificationSuggestion] = []
        for workspace in workspaces:
            confidence = 0.0
            rationale = ""
            terms = WorkspaceClassificationService.TYPE_TERMS.get(workspace.type, ())
            matched_terms = [term for term in terms if term in text]
            if matched_terms:
                confidence = 0.82
                rationale = f"Matched {workspace.type.value} terms: {', '.join(matched_terms[:4])}."
            elif workspace.type == WorkspaceType.FRONTIER_UPDATE and paper.year:
                if paper.year >= current_year - 2:
                    confidence = 0.66
                    rationale = f"Paper year {paper.year} is recent relative to {current_year}."
            if confidence:
                ranked.append(
                    WorkspaceClassificationSuggestion(
                        external_workspace_id=workspace.external_workspace_id,
                        workspace_type=workspace.type,
                        confidence=confidence,
                        rationale=rationale,
                    )
                )
        if not ranked and workspaces:
            fallback = next(
                (workspace for workspace in workspaces if workspace.type == WorkspaceType.CUSTOM),
                workspaces[0],
            )
            ranked.append(
                WorkspaceClassificationSuggestion(
                    external_workspace_id=fallback.external_workspace_id,
                    workspace_type=fallback.type,
                    confidence=0.35,
                    rationale="No strong keyword match; assigned as a low-confidence default.",
                )
            )
        ranked.sort(key=lambda item: item.confidence, reverse=True)
        return ranked[:3]
