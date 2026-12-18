from collections.abc import Iterable
from operator import attrgetter
from typing import Any

from adaptix import P, loader

from src.infra.adapters.discord.context import ObservationContext
from src.infra.adapters.discord.convertors.reaction import DiscordReactionConvertor
from src.infra.adapters.discord.dto.reaction import (
    DiscordEmojiTarget,
    DiscordReactionAddition,
    DiscordReactionChange,
    DiscordReactionPage,
    DiscordReactionSnapshot,
    DiscordReactionTarget,
    DiscordReactionUser,
)
from src.infra.adapters.discord.loader import DiscordPayloadLoader
from src.infra.adapters.discord.validators.reaction import DiscordReactionValidator
from src.infra.adapters.message_broker.integration_events.reaction_observation import (
    EmojiReactionClearObservedIntegrationEvent,
    ReactionAdditionObservedIntegrationEvent,
    ReactionClearObservedIntegrationEvent,
    ReactionRemovalObservedIntegrationEvent,
    ReactionSnapshotObservedIntegrationEvent,
)


class DiscordReactionFactory:
    def __init__(
        self,
        validator: DiscordReactionValidator,
        convertor: DiscordReactionConvertor,
    ) -> None:
        self._validator = validator
        self._convertor = convertor
        self._loader = DiscordPayloadLoader(
            "reaction",
            recipe=[
                loader(
                    P[DiscordReactionUser].id
                    | P[DiscordReactionSnapshot].id
                    | P.guild_id
                    | P.channel_id
                    | P.message_id
                    | P.user_id
                    | P.message_author_id,
                    validator.snowflake,
                ),
                loader(P.type, validator.reaction_type),
            ],
        )

    def from_add(
        self, payload: dict[str, Any], context: ObservationContext
    ) -> ReactionAdditionObservedIntegrationEvent | None:
        if "guild_id" not in payload:
            return None

        dto = self._loader.load(payload, DiscordReactionAddition)
        self._validator.change(dto)
        return self._convertor.from_add(dto, self._validator.context(context))

    def from_remove(
        self, payload: dict[str, Any], context: ObservationContext
    ) -> ReactionRemovalObservedIntegrationEvent | None:
        if "guild_id" not in payload:
            return None

        dto = self._loader.load(payload, DiscordReactionChange)
        self._validator.change(dto)
        return self._convertor.from_remove(dto, self._validator.context(context))

    def from_remove_all(
        self, payload: dict[str, Any], context: ObservationContext
    ) -> ReactionClearObservedIntegrationEvent | None:
        if "guild_id" not in payload:
            return None

        dto = self._loader.load(payload, DiscordReactionTarget)
        return self._convertor.from_remove_all(dto, self._validator.context(context))

    def from_remove_emoji(
        self, payload: dict[str, Any], context: ObservationContext
    ) -> EmojiReactionClearObservedIntegrationEvent | None:
        if "guild_id" not in payload:
            return None

        dto = self._loader.load(payload, DiscordEmojiTarget)
        self._validator.emoji(dto.emoji)
        return self._convertor.from_remove_emoji(dto, self._validator.context(context))

    def from_snapshot(
        self,
        message: dict[str, Any],
        context: ObservationContext,
        *,
        guild_id: str,
        channel_id: str,
        message_id: str,
        pages: Iterable[dict[str, Any]],
    ) -> ReactionSnapshotObservedIntegrationEvent:
        snapshot = self._loader.load(
            {"guild_id": guild_id, **message}, DiscordReactionSnapshot
        )
        loaded = tuple(self._loader.load(page, DiscordReactionPage) for page in pages)
        self._validator.snapshot(
            snapshot,
            loaded,
            guild_id=guild_id,
            channel_id=channel_id,
            message_id=message_id,
        )
        reactions = sorted(
            (
                self._convertor.from_user(user, page.emoji, page.type)
                for page in loaded
                for user in page.users
            ),
            key=attrgetter(
                "emoji_key.kind", "emoji_key.value", "reaction_type", "user_id"
            ),
        )

        return self._convertor.from_snapshot(
            snapshot, self._validator.context(context), tuple(reactions)
        )
