from dataclasses import replace
from typing import Any
from uuid import uuid4

from src.bootstrap.ioc.container import create_container
from src.infra.adapters.discord.context import ObservationContext
from src.infra.adapters.discord.convertors.message import DiscordMessageConvertor
from src.infra.adapters.discord.factory import DiscordObservationFactory
from src.infra.adapters.discord.policies.message import MessageCollectionPolicy
from src.infra.adapters.discord.validators.message import DiscordMessageValidator
from src.infra.adapters.message_broker.protobuf.convertor import ProtobufEventConvertor


async def test_convertors_share_only_application_state(
    message: dict[str, Any], context: ObservationContext
) -> None:
    message["content"] = "private"
    async with create_container() as app:
        async with app() as request:
            discord = await request.get(DiscordObservationFactory)
            convertor = await request.get(DiscordMessageConvertor)
            validator = await request.get(DiscordMessageValidator)
            policy = await request.get(MessageCollectionPolicy)
            protobuf = await request.get(ProtobufEventConvertor)
            first = discord.from_gateway(
                message, replace(context, content_available=True, collect_text=True)
            )
            assert first is not None
            assert first.content is not None and first.content.text == "private"
            assert "private" not in repr(first)
            assert protobuf.to_message(first).HasField("content")

        async with app() as request:
            assert await request.get(DiscordObservationFactory) is discord
            assert await request.get(DiscordMessageConvertor) is convertor
            assert await request.get(DiscordMessageValidator) is validator
            assert await request.get(MessageCollectionPolicy) is policy
            assert await request.get(ProtobufEventConvertor) is protobuf
            other = replace(context, observation_id=uuid4(), event_id=uuid4())
            second = discord.from_gateway(message, other)
            assert second is not None
            assert second.event_id == other.event_id
            assert second.observation_id == other.observation_id
            assert second.content is None
            assert not protobuf.to_message(second).HasField("content")

    async with create_container() as app:
        assert await app.get(DiscordObservationFactory) is not discord
        assert await app.get(ProtobufEventConvertor) is not protobuf
