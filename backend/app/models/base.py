from datetime import datetime, timezone

from sqlalchemy import Column, DateTime


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class TimestampMixin:
    criado_em = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    atualizado_em = Column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )
