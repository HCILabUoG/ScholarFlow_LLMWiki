from llm_wiki.models.enums import WorkspaceType
from llm_wiki.schemas.common import APIModel
from llm_wiki.schemas.paper import PaperWorkspaceAssignmentRead


class WorkspaceClassificationSuggestion(APIModel):
    external_workspace_id: str
    workspace_type: WorkspaceType
    confidence: float
    rationale: str


class WorkspaceClassificationResult(APIModel):
    paper_id: str
    suggestions: list[WorkspaceClassificationSuggestion]
    assignments: list[PaperWorkspaceAssignmentRead] = []
