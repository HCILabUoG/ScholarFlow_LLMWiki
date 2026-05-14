from fastapi import HTTPException, status

from llm_wiki.integrations.saas_client import SaaSClientError, SaaSNotFoundError
from llm_wiki.services.common import ApprovalRequiredError, NotFoundError, ValidationError


def to_http_exception(exc: Exception) -> HTTPException:
    if isinstance(exc, (NotFoundError, SaaSNotFoundError)):
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    if isinstance(exc, ApprovalRequiredError):
        return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    if isinstance(exc, ValidationError):
        return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))
    if isinstance(exc, SaaSClientError):
        return HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc))
    return HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc))
