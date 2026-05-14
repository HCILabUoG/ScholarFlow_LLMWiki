import llm_wiki.models  # noqa: F401
from llm_wiki.db.base import Base
from llm_wiki.db.session import engine


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
