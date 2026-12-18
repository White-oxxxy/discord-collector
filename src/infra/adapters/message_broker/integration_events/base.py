from dataclasses import dataclass
from datetime import datetime
from typing import Literal
from uuid import UUID


@dataclass(
    frozen=True,
    slots=True,
    kw_only=True,
)
class BaseIntegrationEvent:
    event_id: UUID
    event_type: str
    event_version: int = 1
    aggregate_id: str
    aggregate_type: str
    aggregate_version: int | None = None
    accurate_at: datetime
    source_context: Literal["Collector"] = "Collector"
