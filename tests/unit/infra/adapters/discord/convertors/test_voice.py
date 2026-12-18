import pytest

from src.infra.adapters.discord.context import ObservationContext
from src.infra.adapters.discord.convertors.voice import DiscordVoiceConvertor
from src.infra.adapters.discord.dto.voice import DiscordVoiceConnection
from src.infra.adapters.message_broker.integration_events.voice_observation import (
    ObservedVoiceFlags,
)


@pytest.mark.parametrize(
    ("field", "expected"),
    [
        ("mute", "muted"),
        ("deaf", "deafened"),
        ("self_mute", "self_muted"),
        ("self_deaf", "self_deafened"),
        ("suppress", "suppressed"),
    ],
)
def test_independent_flags(
    context: ObservationContext, field: str, expected: str
) -> None:
    state = DiscordVoiceConnection(
        guild_id="11",
        user_id="22",
        channel_id="33",
        mute=field == "mute",
        deaf=field == "deaf",
        self_mute=field == "self_mute",
        self_deaf=field == "self_deaf",
        suppress=field == "suppress",
    )
    event = DiscordVoiceConvertor.from_gateway(state, context)
    assert event.flags == ObservedVoiceFlags(
        muted=expected == "muted",
        deafened=expected == "deafened",
        self_muted=expected == "self_muted",
        self_deafened=expected == "self_deafened",
        suppressed=expected == "suppressed",
    )
    assert event.connected
    assert event.observation_id == context.observation_id
