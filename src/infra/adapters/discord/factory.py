from datetime import datetime
from typing import Any

from adaptix import Chain, P, loader

from src.infra.adapters.discord.context import ObservationContext
from src.infra.adapters.discord.convertors.message import DiscordMessageConvertor
from src.infra.adapters.discord.dto.message import (
    DiscordBulkDeletion,
    DiscordMessage,
    DiscordMessageRef,
    DiscordMessageUpdate,
)
from src.infra.adapters.discord.loader import DiscordPayloadLoader
from src.infra.adapters.discord.policies.message import MessageCollectionPolicy
from src.infra.adapters.discord.validators.message import DiscordMessageValidator
from src.infra.adapters.message_broker.integration_events.message import (
    MessageDeletionObservedIntegrationEvent,
    MessageObservedIntegrationEvent,
    MessagesBulkDeletionObservedIntegrationEvent,
    MessageUpdateObservedIntegrationEvent,
)


class DiscordObservationFactory:
    def __init__(
        self,
        validator: DiscordMessageValidator,
        policy: MessageCollectionPolicy,
        convertor: DiscordMessageConvertor,
    ) -> None:
        self._validator = validator
        self._policy = policy
        self._convertor = convertor
        self._loader = DiscordPayloadLoader(
            "message",
            recipe=[
                loader(
                    P.id | P.guild_id | P.channel_id | P.webhook_id, validator.snowflake
                ),
                loader(P[DiscordBulkDeletion].ids, validator.message_ids),
                loader(P[DiscordMessage].type, validator.message_type),
                loader(datetime, validator.utc, chain=Chain.LAST),
            ],
        )

    def from_gateway(
        self, message: dict[str, Any], context: ObservationContext
    ) -> MessageObservedIntegrationEvent | None:
        if not self._accepts(message):
            return None

        dto = self._loader.load(self._select(message, context), DiscordMessage)
        self._validator.validate(dto)

        return self._convertor.from_gateway(
            dto, self._validator.context(context), self._policy.collect(dto)
        )

    def from_history(
        self,
        message: dict[str, Any],
        context: ObservationContext,
        *,
        guild_id: str,
        channel_id: str,
    ) -> MessageObservedIntegrationEvent:
        payload = self._select(message, context)
        payload.setdefault("guild_id", guild_id)
        if not self._accepts(payload):
            raise ValueError("Message outside requested guild channel")

        dto = self._loader.load(payload, DiscordMessage)
        self._validator.validate_history(dto, guild_id=guild_id, channel_id=channel_id)
        self._validator.validate(dto)

        return self._convertor.from_history(
            dto, self._validator.context(context), self._policy.collect(dto)
        )

    def from_update(
        self, message: dict[str, Any], context: ObservationContext
    ) -> MessageUpdateObservedIntegrationEvent | None:
        if not self._accepts(message):
            return None

        dto = self._loader.load(self._select(message, context), DiscordMessageUpdate)
        content = self._policy.collect(dto)
        if not self._policy.accepts_update(
            dto, content, timestamp_present="edited_timestamp" in message
        ):
            return None

        return self._convertor.from_update(
            dto, self._validator.context(context), content
        )

    def from_delete(
        self, message: dict[str, Any], context: ObservationContext
    ) -> MessageDeletionObservedIntegrationEvent | None:
        if not self._accepts(message):
            return None

        dto = self._loader.load(message, DiscordMessageRef)

        return self._convertor.from_delete(dto, self._validator.context(context))

    def from_bulk_delete(
        self, message: dict[str, Any], context: ObservationContext
    ) -> MessagesBulkDeletionObservedIntegrationEvent | None:
        if not self._accepts(message):
            return None

        dto = self._loader.load(message, DiscordBulkDeletion)

        return self._convertor.from_bulk_delete(dto, self._validator.context(context))

    def _accepts(self, message: dict[str, Any]) -> bool:
        return self._policy.accepts(
            has_guild="guild_id" in message, flags=message.get("flags", 0)
        )

    def _select(
        self, message: dict[str, Any], context: ObservationContext
    ) -> dict[str, Any]:
        excluded = self._policy.excluded_fields(
            context,
            webhook="webhook_id" in message,
            has_attachments="attachments" in message,
        )

        return {key: value for key, value in message.items() if key not in excluded}
