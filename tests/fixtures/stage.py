from collections.abc import AsyncIterator
from typing import Any

import pytest

from src.bootstrap.ioc.container import create_container
from src.infra.adapters.discord.stage_factory import DiscordStageFactory


@pytest.fixture
async def stage() -> AsyncIterator[DiscordStageFactory]:
    async with create_container() as app:
        yield await app.get(DiscordStageFactory)


@pytest.fixture
def stage_instance() -> dict[str, Any]:
    return {
        "guild_id": "11",
        "channel_id": "33",
        "id": "44",
        "topic": "Вопросы",
        "privacy_level": 2,
        "guild_scheduled_event_id": "55",
    }
