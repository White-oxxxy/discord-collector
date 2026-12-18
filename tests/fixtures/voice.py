from collections.abc import AsyncIterator
from typing import Any

import pytest

from src.bootstrap.ioc.container import create_container
from src.infra.adapters.discord.voice_factory import DiscordVoiceFactory


@pytest.fixture
async def voice() -> AsyncIterator[DiscordVoiceFactory]:
    async with create_container() as app:
        yield await app.get(DiscordVoiceFactory)


@pytest.fixture
def voice_state() -> dict[str, Any]:
    return {
        "guild_id": "11",
        "user_id": "22",
        "channel_id": "33",
        "session_id": "private",
        "member": {"user": {"id": "22", "username": "private"}},
        "mute": False,
        "deaf": True,
        "self_mute": True,
        "self_deaf": False,
        "suppress": True,
        "self_video": False,
        "self_stream": True,
        "request_to_speak_timestamp": "2026-03-10T00:00:00Z",
    }
