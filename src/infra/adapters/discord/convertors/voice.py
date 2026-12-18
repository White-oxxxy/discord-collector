from adaptix import P
from adaptix.conversion import (
    allow_unlinked_optional,
    impl_converter,
    link,
    link_constant,
    link_function,
)

from src.infra.adapters.discord.context import ObservationContext
from src.infra.adapters.discord.convertors.base import OBSERVATION
from src.infra.adapters.discord.dto.voice import (
    DiscordVoiceConnection,
    DiscordVoiceMember,
)
from src.infra.adapters.message_broker.integration_events.voice_observation import (
    ObservedVoiceFlags,
    VoiceObservationInterruptedIntegrationEvent,
    VoiceStateObservedIntegrationEvent,
)


@impl_converter(
    recipe=[
        link(P.mute, P.muted),
        link(P.deaf, P.deafened),
        link(P.self_mute, P.self_muted),
        link(P.self_deaf, P.self_deafened),
        link(P.suppress, P.suppressed),
    ]
)
def _flags(connection: DiscordVoiceConnection) -> ObservedVoiceFlags: ...


_CONNECTED = (
    *OBSERVATION,
    link_constant(P.connected, value=True),
    link_function(_flags, P.flags),
)
_DISCONNECTED = (
    *OBSERVATION,
    link_constant(P.connected, value=False),
    allow_unlinked_optional(P.channel_id | P.flags),
)
_GATEWAY = link_constant(P.source, value="gateway")
_SNAPSHOT = link_constant(P.source, value="reconciliation")


class DiscordVoiceConvertor:
    @staticmethod
    @impl_converter(recipe=[*_CONNECTED, _GATEWAY])
    def from_gateway(
        connection: DiscordVoiceConnection, context: ObservationContext
    ) -> VoiceStateObservedIntegrationEvent: ...

    @staticmethod
    @impl_converter(recipe=[*_CONNECTED, _SNAPSHOT])
    def from_snapshot(
        connection: DiscordVoiceConnection, context: ObservationContext
    ) -> VoiceStateObservedIntegrationEvent: ...

    @staticmethod
    @impl_converter(recipe=[*_DISCONNECTED, _GATEWAY])
    def from_disconnect(
        member: DiscordVoiceMember, context: ObservationContext
    ) -> VoiceStateObservedIntegrationEvent: ...

    @staticmethod
    @impl_converter(recipe=[*_DISCONNECTED, _SNAPSHOT])
    def from_absence(
        member: DiscordVoiceMember, context: ObservationContext
    ) -> VoiceStateObservedIntegrationEvent: ...

    @staticmethod
    @impl_converter(recipe=[*OBSERVATION, _GATEWAY])
    def from_interruption(
        member: DiscordVoiceMember, context: ObservationContext
    ) -> VoiceObservationInterruptedIntegrationEvent: ...
