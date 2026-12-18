from typing import Any

import pytest

from src.infra.adapters.discord.context import ObservationContext
from src.infra.adapters.discord.voice_factory import DiscordVoiceFactory


def test_guild_only(
    voice: DiscordVoiceFactory, context: ObservationContext, voice_state: dict[str, Any]
) -> None:
    del voice_state["guild_id"]
    assert voice.from_gateway(voice_state, context) is None
    snapshot = voice.from_snapshot(voice_state, context, guild_id="11")
    assert snapshot.guild_id == "11" and snapshot.source == "reconciliation"
    assert "guild_id" not in voice_state
    assert "private" not in repr(snapshot)


@pytest.mark.parametrize(
    "field",
    ["channel_id", "user_id", "mute", "deaf", "self_mute", "self_deaf", "suppress"],
)
def test_missing_state(
    voice: DiscordVoiceFactory,
    context: ObservationContext,
    voice_state: dict[str, Any],
    field: str,
) -> None:
    del voice_state[field]
    with pytest.raises(ValueError):
        voice.from_gateway(voice_state, context)
    with pytest.raises(ValueError):
        voice.from_snapshot(voice_state, context, guild_id="11")


@pytest.mark.parametrize(
    "changes",
    [
        {"channel_id": ""},
        {"user_id": "0"},
        {"guild_id": None},
        {"mute": 0},
        {"deaf": "true"},
        {"suppress": None},
    ],
)
def test_bad_voice_state(
    voice: DiscordVoiceFactory,
    context: ObservationContext,
    voice_state: dict[str, Any],
    changes: dict[str, Any],
) -> None:
    with pytest.raises(ValueError):
        voice.from_gateway(voice_state | changes, context)


def test_wrong_guild(
    voice: DiscordVoiceFactory, context: ObservationContext, voice_state: dict[str, Any]
) -> None:
    with pytest.raises(ValueError, match="outside requested"):
        voice.from_snapshot(voice_state, context, guild_id="99")


def test_disconnect_and_interruption(
    voice: DiscordVoiceFactory, context: ObservationContext
) -> None:
    state = {"guild_id": "11", "user_id": "22", "channel_id": None}
    leave = voice.from_gateway(state, context)
    assert leave is not None
    assert leave.source == "gateway" and leave.connected is False
    assert leave.flags is leave.channel_id is None
    absent = voice.from_snapshot(state, context, guild_id="11")
    assert absent.source == "reconciliation" and absent.connected is False
    gap = voice.from_interruption(context, guild_id="11", user_id="22")
    assert gap.event_type == "voice.observation_interrupted"
    assert gap.observed_at == context.observed_at
    with pytest.raises(ValueError):
        voice.from_interruption(context, guild_id="11", user_id="0")
