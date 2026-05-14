from typing import TypeVar
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from llm_wiki.db.base import Base

ModelT = TypeVar("ModelT", bound=Base)


class ServiceError(RuntimeError):
    pass


class NotFoundError(ServiceError):
    pass


class ValidationError(ServiceError):
    pass


class ApprovalRequiredError(ServiceError):
    pass


def parse_uuid(value: str) -> UUID | None:
    try:
        return UUID(str(value))
    except (TypeError, ValueError):
        return None


def get_or_404(db: Session, model: type[ModelT], item_id: UUID, label: str) -> ModelT:
    item = db.get(model, item_id)
    if item is None:
        raise NotFoundError(f"{label} not found")
    return item


def scalar_one_or_none(db: Session, statement):
    return db.scalars(statement).one_or_none()


def resolve_by_uuid_or_external(
    db: Session,
    model: type[ModelT],
    value: str,
    external_field,
    label: str,
) -> ModelT:
    item_uuid = parse_uuid(value)
    if item_uuid is not None:
        item = db.get(model, item_uuid)
        if item is not None:
            return item
    statement = select(model).where(external_field == value)
    item = db.scalars(statement).first()
    if item is None:
        raise NotFoundError(f"{label} not found: {value}")
    return item
