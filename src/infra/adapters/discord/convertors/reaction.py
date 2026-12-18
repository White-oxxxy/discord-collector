from typing import Literal

from adaptix import P
from adaptix.conversion import (
    from_param,
    impl_converter,
    link,
    link_constant,
    link_function,
)

from src.infra.adapters.discord.context import ObservationContext
from src.infra.adapters.discord.convertors.base import OBSERVATION
from src.infra.adapters.discord.dto.reaction import (
    DiscordEmoji,
    DiscordEmojiTarget,
    DiscordReactionAddition,
    DiscordReactionChange,
    DiscordReactionSnapshot,
    DiscordReactionTarget,
    DiscordReactionUser,
)
from src.infra.adapters.message_broker.integration_events.reaction_observation import (
    EmojiReactionClearObservedIntegrationEvent,
    ObservedEmoji,
    ObservedReaction,
    ReactionAdditionObservedIntegrationEvent,
    ReactionClearObservedIntegrationEvent,
    ReactionRemovalObservedIntegrationEvent,
    ReactionSnapshotObservedIntegrationEvent,
)


def _emoji(emoji: DiscordEmoji) -> ObservedEmoji:
    if emoji.id is not None:
        return ObservedEmoji(kind="custom", value=emoji.id)
    return ObservedEmoji(kind="unicode", value=emoji.name or "")


def _type(value: int) -> Literal["normal", "burst"]:
    return "burst" if value else "normal"


@impl_converter(
    recipe=[
        link(P.emoji, P.emoji_key, coercer=_emoji),
        link(P.type, P.reaction_type, coercer=_type),
    ]
)
def _reaction(change: DiscordReactionChange) -> ObservedReaction: ...


_GATEWAY = (*OBSERVATION, link_constant(P.source, value="gateway"))


class DiscordReactionConvertor:
    @staticmethod
    @impl_converter(recipe=[*_GATEWAY, link_function(_reaction, P.reaction)])
    def from_add(
        change: DiscordReactionAddition, context: ObservationContext
    ) -> ReactionAdditionObservedIntegrationEvent: ...

    @staticmethod
    @impl_converter(recipe=[*_GATEWAY, link_function(_reaction, P.reaction)])
    def from_remove(
        change: DiscordReactionChange, context: ObservationContext
    ) -> ReactionRemovalObservedIntegrationEvent: ...

    @staticmethod
    @impl_converter(recipe=[*_GATEWAY])
    def from_remove_all(
        target: DiscordReactionTarget, context: ObservationContext
    ) -> ReactionClearObservedIntegrationEvent: ...

    @staticmethod
    @impl_converter(recipe=[*_GATEWAY, link(P.emoji, P.emoji_key, coercer=_emoji)])
    def from_remove_emoji(
        target: DiscordEmojiTarget, context: ObservationContext
    ) -> EmojiReactionClearObservedIntegrationEvent: ...

    @staticmethod
    @impl_converter(
        recipe=[
            link(P.id, P.user_id),
            link(from_param("emoji"), P.emoji_key, coercer=_emoji),
            link(from_param("reaction_type"), P.reaction_type, coercer=_type),
        ]
    )
    def from_user(
        user: DiscordReactionUser, emoji: DiscordEmoji, reaction_type: int
    ) -> ObservedReaction: ...

    @staticmethod
    @impl_converter(
        recipe=[
            *OBSERVATION,
            link(P.id, P.message_id),
            link_constant(P.source, value="reconciliation"),
            link_constant(P.complete, value=True),
            link(from_param("reactions"), P.reactions),
        ]
    )
    def from_snapshot(
        snapshot: DiscordReactionSnapshot,
        context: ObservationContext,
        reactions: tuple[ObservedReaction, ...],
    ) -> ReactionSnapshotObservedIntegrationEvent: ...
