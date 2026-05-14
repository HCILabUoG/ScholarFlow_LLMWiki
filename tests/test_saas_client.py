import pytest

from llm_wiki.integrations.saas_client import MockSaaSClient, SaaSNotFoundError


def test_mock_saas_client_fetches_knowledge_base_and_workspaces() -> None:
    client = MockSaaSClient()

    kb = client.get_knowledge_base("kb_001")
    workspaces = client.list_workspaces("kb_001")

    assert kb.title == "AI Research Assistant Knowledge Base"
    assert {workspace.type for workspace in workspaces} >= {"theory", "method", "existing_study"}


def test_mock_saas_client_handles_missing_knowledge_base() -> None:
    client = MockSaaSClient()

    with pytest.raises(SaaSNotFoundError):
        client.get_knowledge_base("missing")


def test_mock_saas_client_pushes_wiki_draft_and_fetches_review_decision() -> None:
    client = MockSaaSClient()

    response = client.push_wiki_draft("kb_001", "ws_method", {"id": "wiki_001", "title": "Draft"})
    decision = client.get_review_decision(response["external_wiki_page_id"])

    assert response["accepted"] is True
    assert decision.approved is True
