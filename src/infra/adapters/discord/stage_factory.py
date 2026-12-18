from typing import Any

from adaptix import P, loader

from src.infra.adapters.discord.context import ObservationContext
from src.infra.adapters.discord.convertors.stage import DiscordStageConvertor
from src.infra.adapters.discord.dto.stage import DiscordStageInstance, DiscordStageRef
from src.infra.adapters.discord.loader import DiscordPayloadLoader
from src.infra.adapters.discord.validators.stage import DiscordStageValidator
from src.infra.adapters.message_broker.integration_events.stage_observation import (
    StageDeletionObservedIntegrationEvent,
    StageInstanceObservedIntegrationEvent,
    StageUpdateObservedIntegrationEvent,
)


class DiscordStageFactory:
    def __init__(
        self, validator: DiscordStageValidator, convertor: DiscordStageConvertor
    ) -> None:
        self._validator = validator
        self._convertor = convertor
        self._loader = DiscordPayloadLoader(
            "stage",
            recipe=[
                loader(P.guild_id | P.channel_id | P.id, validator.snowflake),
                loader(P.topic, validator.topic),
            ],
        )

    def from_create(
        self, payload: dict[str, Any], context: ObservationContext
    ) -> StageInstanceObservedIntegrationEvent:
        stage = self._loader.load(payload, DiscordStageInstance)
        return self._convertor.from_create(stage, self._validator.context(context))

    def from_snapshot(
        self, payload: dict[str, Any], context: ObservationContext, *, guild_id: str
    ) -> StageInstanceObservedIntegrationEvent:
        stage = self._loader.load(payload, DiscordStageInstance)
        self._validator.guild(stage.guild_id, guild_id)
        return self._convertor.from_snapshot(stage, self._validator.context(context))

    def from_update(
        self, payload: dict[str, Any], context: ObservationContext
    ) -> StageUpdateObservedIntegrationEvent:
        stage = self._loader.load(payload, DiscordStageInstance)
        return self._convertor.from_update(stage, self._validator.context(context))

    def from_delete(
        self, payload: dict[str, Any], context: ObservationContext
    ) -> StageDeletionObservedIntegrationEvent:
        stage = self._loader.load(payload, DiscordStageRef)
        return self._convertor.from_delete(stage, self._validator.context(context))
