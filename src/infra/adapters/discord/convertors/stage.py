from adaptix import P
from adaptix.conversion import impl_converter, link, link_constant

from src.infra.adapters.discord.context import ObservationContext
from src.infra.adapters.discord.convertors.base import OBSERVATION
from src.infra.adapters.discord.dto.stage import DiscordStageInstance, DiscordStageRef
from src.infra.adapters.message_broker.integration_events.stage_observation import (
    StageDeletionObservedIntegrationEvent,
    StageInstanceObservedIntegrationEvent,
    StageUpdateObservedIntegrationEvent,
)

_STAGE = (*OBSERVATION, link(P.id, P.stage_instance_id))
_GATEWAY = (*_STAGE, link_constant(P.source, value="gateway"))


class DiscordStageConvertor:
    @staticmethod
    @impl_converter(recipe=[*_GATEWAY])
    def from_create(
        stage: DiscordStageInstance, context: ObservationContext
    ) -> StageInstanceObservedIntegrationEvent: ...

    @staticmethod
    @impl_converter(recipe=[*_STAGE, link_constant(P.source, value="reconciliation")])
    def from_snapshot(
        stage: DiscordStageInstance, context: ObservationContext
    ) -> StageInstanceObservedIntegrationEvent: ...

    @staticmethod
    @impl_converter(recipe=[*_GATEWAY])
    def from_update(
        stage: DiscordStageInstance, context: ObservationContext
    ) -> StageUpdateObservedIntegrationEvent: ...

    @staticmethod
    @impl_converter(recipe=[*_GATEWAY])
    def from_delete(
        stage: DiscordStageRef, context: ObservationContext
    ) -> StageDeletionObservedIntegrationEvent: ...
