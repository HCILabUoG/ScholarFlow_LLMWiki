from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from llm_wiki.models import WikiPage
from llm_wiki.models.enums import WikiPageStatus


class RetrievalService:
    @staticmethod
    def keyword_search_wiki_pages(
        db: Session,
        external_kb_id: str,
        *,
        query: str | None = None,
        external_workspace_id: str | None = None,
        page_type: str | None = None,
        limit: int = 20,
    ) -> list[WikiPage]:
        statement = select(WikiPage).where(
            WikiPage.external_kb_id == external_kb_id,
            WikiPage.status == WikiPageStatus.PUBLISHED,
        )
        if external_workspace_id:
            statement = statement.where(WikiPage.external_workspace_id == external_workspace_id)
        if page_type:
            statement = statement.where(WikiPage.page_type == page_type)
        if query:
            terms = [term.strip() for term in query.split() if term.strip()]
            for term in terms:
                pattern = f"%{term}%"
                statement = statement.where(
                    or_(
                        WikiPage.title.ilike(pattern),
                        WikiPage.summary.ilike(pattern),
                        WikiPage.content.ilike(pattern),
                    )
                )
        return list(db.scalars(statement.order_by(WikiPage.published_at.desc()).limit(limit)))

    @staticmethod
    def optional_semantic_search_wiki_pages(*args, **kwargs) -> list[WikiPage]:
        return RetrievalService.keyword_search_wiki_pages(*args, **kwargs)
