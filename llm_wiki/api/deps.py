from typing import Annotated

from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from llm_wiki.core.config import settings
from llm_wiki.db.session import get_db
from llm_wiki.integrations.saas_client import SaaSClient, get_saas_client

bearer_scheme = HTTPBearer(auto_error=False)

SessionDep = Annotated[Session, Depends(get_db)]
BearerCredentials = Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)]


def require_service_token(
    credentials: BearerCredentials,
    x_service_token: Annotated[str | None, Header(alias="X-Service-Token")] = None,
    x_api_key: Annotated[str | None, Header(alias="X-API-Key")] = None,
) -> None:
    expected = settings.llm_wiki_service_token
    provided = x_service_token or x_api_key
    if credentials is not None and credentials.scheme.lower() == "bearer":
        provided = provided or credentials.credentials
    if not provided or provided != expected:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Valid service token required",
            headers={"WWW-Authenticate": "Bearer"},
        )


ServiceAuth = Annotated[None, Depends(require_service_token)]


def get_saas_client_dep() -> SaaSClient:
    return get_saas_client(settings)


SaaSClientDep = Annotated[SaaSClient, Depends(get_saas_client_dep)]
