from collections.abc import AsyncIterator
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

import pytest

from src.bootstrap.ioc.container import create_container
from src.infra.adapters.discord.context import ObservationContext
from src.infra.adapters.discord.factory import DiscordObservationFactory
from src.infra.adapters.message_broker.protobuf.convertor import ProtobufEventConvertor
from src.infra.adapters.message_broker.routing import KafkaEventRouter


@pytest.fixture
async def discord() -> AsyncIterator[DiscordObservationFactory]:
    async with create_container() as app:
        yield await app.get(DiscordObservationFactory)


@pytest.fixture
def protobuf() -> ProtobufEventConvertor:
    return ProtobufEventConvertor()


@pytest.fixture
def context() -> ObservationContext:
    return ObservationContext(
        event_id=uuid4(),
        observation_id=uuid4(),
        observed_at=datetime(2026, 12, 18, tzinfo=UTC),
    )


@pytest.fixture
def message() -> dict[str, Any]:
    return {
        "type": 0,
        "id": "18446744073709551615",
        "channel_id": "222",
        "guild_id": "111",
        "timestamp": "2026-12-17T14:12:34.120000+03:00",
        "edited_timestamp": None,
        "author": {"id": "333", "username": "unused"},
        "content": "",
        "attachments": [],
    }


@pytest.fixture
async def router() -> AsyncIterator[KafkaEventRouter]:
    async with create_container() as app:
        yield await app.get(KafkaEventRouter)
