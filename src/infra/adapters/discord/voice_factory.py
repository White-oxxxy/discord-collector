from typing import Any

from adaptix import P, loader

from src.infra.adapters.discord.context import ObservationContext
from src.infra.adapters.discord.convertors.voice import DiscordVoiceConvertor
from src.infra.adapters.discord.dto.voice import (
    DiscordVoiceConnection,
    DiscordVoiceMember,
)
from src.infra.adapters.discord.loader import DiscordPayloadLoader
from src.infra.adapters.discord.validators.base import DiscordObservationValidator
from src.infra.adapters.message_broker.integration_events.voice_observation import (
    VoiceObservationInterruptedIntegrationEvent,
    VoiceStateObservedIntegrationEvent,
)


class DiscordVoiceFactory:
    def __init__(
        self, validator: DiscordObservationValidator, convertor: DiscordVoiceConvertor
    ) -> None:
        self._validator = validator
        self._convertor = convertor
        self._loader = DiscordPayloadLoader(
            "voice",
            recipe=[loader(P.guild_id | P.channel_id | P.user_id, validator.snowflake)],
        )

    def from_gateway(
        self, payload: dict[str, Any], context: ObservationContext
    ) -> VoiceStateObservedIntegrationEvent | None:
        if "guild_id" not in payload:
            return None

        member = self._state(payload)
        context = self._validator.context(context)
        if isinstance(member, DiscordVoiceConnection):
            return self._convertor.from_gateway(member, context)
        return self._convertor.from_disconnect(member, context)

    def from_snapshot(
        self, payload: dict[str, Any], context: ObservationContext, *, guild_id: str
    ) -> VoiceStateObservedIntegrationEvent:
        member = self._state({"guild_id": guild_id, **payload})
        self._validator.guild(member.guild_id, guild_id)
        context = self._validator.context(context)
        if isinstance(member, DiscordVoiceConnection):
            return self._convertor.from_snapshot(member, context)
        return self._convertor.from_absence(member, context)

    def from_interruption(
        self, context: ObservationContext, *, guild_id: str, user_id: str
    ) -> VoiceObservationInterruptedIntegrationEvent:
        member = DiscordVoiceMember(
            guild_id=self._validator.snowflake(guild_id),
            user_id=self._validator.snowflake(user_id),
        )
        return self._convertor.from_interruption(
            member, self._validator.context(context)
        )

    def _state(self, payload: dict[str, Any]) -> DiscordVoiceMember:
        if "channel_id" in payload and payload["channel_id"] is None:
            return self._loader.load(payload, DiscordVoiceMember)
        return self._loader.load(payload, DiscordVoiceConnection)
