from collections.abc import AsyncIterator
from typing import Any

import pytest

from src.bootstrap.ioc.container import create_container
from src.infra.adapters.discord.reaction_factory import DiscordReactionFactory


@pytest.fixture
async def reactions() -> AsyncIterator[DiscordReactionFactory]:
    async with create_container() as app:
        yield await app.get(DiscordReactionFactory)


@pytest.fixture
def addition() -> dict[str, Any]:
    return {
        "guild_id": "11",
        "channel_id": "22",
        "message_id": "33",
        "user_id": "44",
        "emoji": {"id": "55", "name": None},
        "burst": True,
        "type": 1,
        "message_author_id": "66",
        "member": {"user": {"id": "44", "username": "private", "bot": True}},
        "burst_colors": ["#123456"],
    }


@pytest.fixture
def snapshot_message() -> dict[str, Any]:
    return {
        "channel_id": "22",
        "id": "33",
        "reactions": [
            {
                "emoji": {"id": "55", "name": "wave"},
                "count": 3,
                "count_details": {"normal": 2, "burst": 1},
            }
        ],
    }


@pytest.fixture
def pages() -> list[dict[str, Any]]:
    return [
        {
            "channel_id": "22",
            "message_id": "33",
            "emoji": {"id": "55", "name": "renamed"},
            "type": kind,
            "users": [{"id": user_id, "username": "private"}],
        }
        for kind, user_id in ((0, "77"), (1, "44"), (0, "44"))
    ]
