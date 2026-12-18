from operator import attrgetter

from adaptix import P
from adaptix.conversion import allow_unlinked_optional, from_param, link

from src.infra.adapters.discord.context import ObservationContext


def _aggregate_id(context: ObservationContext) -> str:
    return str(context.observation_id)


OBSERVATION = (
    link(from_param("context"), P.event_id, coercer=attrgetter("event_id")),
    link(from_param("context"), P.observation_id, coercer=attrgetter("observation_id")),
    link(from_param("context"), P.aggregate_id, coercer=_aggregate_id),
    link(from_param("context"), P.accurate_at, coercer=attrgetter("observed_at")),
    link(from_param("context"), P.observed_at, coercer=attrgetter("observed_at")),
    allow_unlinked_optional(
        P.event_type
        | P.event_version
        | P.aggregate_type
        | P.aggregate_version
        | P.source_context
    ),
)
