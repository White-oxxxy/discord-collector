from adaptix import P
from adaptix.conversion import (
    from_param,
    impl_converter,
    link,
    link_constant,
)

from src.infra.adapters.discord.context import ObservationContext
from src.infra.adapters.discord.convertors.base import OBSERVATION
from src.infra.adapters.discord.dto.message import (
    CollectedContent,
    CollectedMedia,
    DiscordAuthor,
    DiscordBulkDeletion,
    DiscordMessage,
    DiscordMessageRef,
    DiscordMessageUpdate,
)
from src.infra.adapters.message_broker.integration_events.message import (
    MessageDeletionObservedIntegrationEvent,
    MessageObservedIntegrationEvent,
    MessagesBulkDeletionObservedIntegrationEvent,
    MessageUpdateObservedIntegrationEvent,
    ObservedMedia,
)


def _author_id(author: DiscordAuthor | None) -> str | None:
    return author.id if author is not None else None


def _author_is_bot(author: DiscordAuthor | None) -> bool | None:
    return author.bot if author is not None else None


_OBSERVATION = (*OBSERVATION, link(P.id, P.message_id))
_CONTENT = (
    *_OBSERVATION,
    link(P.author, P.author_id, coercer=_author_id),
    link(P.edited_timestamp, P.edited_at),
    link(from_param("content"), P.content),
    link(P[CollectedMedia].id, P[ObservedMedia].media_id),
)
_ORIGIN = (
    *_CONTENT,
    link(P.author, P.author_is_bot, coercer=_author_is_bot),
    link(P.timestamp, P.sent_at),
    link(P.type, P.message_type),
)


class DiscordMessageConvertor:
    @staticmethod
    @impl_converter(
        recipe=[
            *_ORIGIN,
            link_constant(P[MessageObservedIntegrationEvent].source, value="gateway"),
        ]
    )
    def from_gateway(
        message: DiscordMessage,
        context: ObservationContext,
        content: CollectedContent | None,
    ) -> MessageObservedIntegrationEvent: ...

    @staticmethod
    @impl_converter(
        recipe=[
            *_ORIGIN,
            link_constant(P[MessageObservedIntegrationEvent].source, value="history"),
        ]
    )
    def from_history(
        message: DiscordMessage,
        context: ObservationContext,
        content: CollectedContent | None,
    ) -> MessageObservedIntegrationEvent: ...

    @staticmethod
    @impl_converter(
        recipe=[
            *_CONTENT,
            link_constant(
                P[MessageUpdateObservedIntegrationEvent].source, value="gateway"
            ),
        ]
    )
    def from_update(
        message: DiscordMessageUpdate,
        context: ObservationContext,
        content: CollectedContent | None,
    ) -> MessageUpdateObservedIntegrationEvent: ...

    @staticmethod
    @impl_converter(
        recipe=[
            *_OBSERVATION,
            link_constant(
                P[MessageDeletionObservedIntegrationEvent].source, value="gateway"
            ),
        ]
    )
    def from_delete(
        message: DiscordMessageRef, context: ObservationContext
    ) -> MessageDeletionObservedIntegrationEvent: ...

    @staticmethod
    @impl_converter(
        recipe=[
            *_OBSERVATION,
            link(P.ids, P.message_ids),
            link_constant(
                P[MessagesBulkDeletionObservedIntegrationEvent].source, value="gateway"
            ),
        ]
    )
    def from_bulk_delete(
        message: DiscordBulkDeletion, context: ObservationContext
    ) -> MessagesBulkDeletionObservedIntegrationEvent: ...
