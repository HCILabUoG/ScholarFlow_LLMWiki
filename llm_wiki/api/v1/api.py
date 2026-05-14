from fastapi import APIRouter

from llm_wiki.api.v1.endpoints import papers, sync, wiki_pages

api_router = APIRouter()

api_router.include_router(sync.router)
api_router.include_router(papers.router)
api_router.include_router(wiki_pages.router)
