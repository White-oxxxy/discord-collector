from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(
    frozen=True,
    slots=True,
    kw_only=True,
)
class ObservationContext:
    observation_id: UUID
    event_id: UUID
    observed_at: datetime
    content_available: bool = False
    collect_text: bool = False
    collect_media: bool = False
