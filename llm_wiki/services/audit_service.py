from typing import Any

from sqlalchemy.orm import Session

from llm_wiki.models import AuditLog


class AuditService:
    @staticmethod
    def record(
        db: Session,
        *,
        action: str,
        resource_type: str,
        resource_id: str | None = None,
        actor: str = "llm_wiki",
        details: dict[str, Any] | None = None,
    ) -> AuditLog:
        log = AuditLog(
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            actor=actor,
            details=details or {},
        )
        db.add(log)
        return log
