import tomllib
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from typing import Any

from google.protobuf.json_format import MessageToDict

from src.infra.adapters.discord.context import ObservationContext
from src.infra.adapters.discord.factory import DiscordObservationFactory
from src.infra.adapters.message_broker.protobuf import convertor
from src.infra.adapters.message_broker.protobuf.convertor import ProtobufEventConvertor
from src.infra.adapters.message_broker.routing import KafkaEventRouter


def test_contract_identity(
    router: KafkaEventRouter,
    discord: DiscordObservationFactory,
    protobuf: ProtobufEventConvertor,
    message: dict[str, Any],
    context: ObservationContext,
) -> None:
    directory = Path(convertor.__file__).parent
    manifest = tomllib.loads((directory / "events.lock").read_text())
    assert (
        manifest["sha256"] == sha256((directory / "events.pb").read_bytes()).hexdigest()
    )
    event = discord.from_gateway(message, context)
    assert event is not None
    assert router.route(event) == ("discord.collector.messages.v1", "111:222")
    payload = protobuf.to_message(event)
    name = payload.DESCRIPTOR.name
    assert payload.DESCRIPTOR.full_name == f"discord.events.v1.{name}"
    assert event.event_version == 1
    assert manifest["events"]["v1"][name] == {
        "source_context": event.source_context,
        "event_type": event.event_type,
        "aggregate_type": event.aggregate_type,
    }
    assert payload.HasField("message_type")
    assert payload.HasField("author_is_bot")
    assert not payload.HasField("content")


def test_observed_empty_content(
    discord: DiscordObservationFactory,
    protobuf: ProtobufEventConvertor,
    message: dict[str, Any],
    context: ObservationContext,
) -> None:
    policy = replace(
        context, content_available=True, collect_text=True, collect_media=True
    )
    event = discord.from_gateway(message, policy)
    assert event is not None
    data = MessageToDict(protobuf.to_message(event))
    assert data["content"] == {"text": "", "media": {}}


def test_only_media_metadata_is_published(
    discord: DiscordObservationFactory,
    protobuf: ProtobufEventConvertor,
    message: dict[str, Any],
    context: ObservationContext,
) -> None:
    policy = replace(context, content_available=True, collect_media=True)
    message["attachments"] = [
        {
            "id": "44",
            "filename": "pic.png",
            "content_type": "image/png",
            "url": "https://cdn.example/?secret",
        },
        {"id": "55", "filename": "test.GIF"},
        {"id": "66", "filename": "note.txt", "content_type": "text/plain"},
    ]
    message["sticker_items"] = [{"id": "77", "name": "sticker"}]
    event = discord.from_gateway(message, policy)
    assert event is not None
    payload = protobuf.to_message(event)
    assert b"secret" not in payload.SerializeToString()
    items = MessageToDict(payload)["content"]["media"]["items"]
    assert [(item["kind"], item["mediaId"]) for item in items] == [
        ("image", "44"),
        ("gif", "55"),
        ("sticker", "77"),
    ]


def test_history_webhook(
    discord: DiscordObservationFactory,
    protobuf: ProtobufEventConvertor,
    message: dict[str, Any],
    context: ObservationContext,
) -> None:
    del message["guild_id"]
    message["webhook_id"] = "333"
    message["edited_timestamp"] = "2026-12-17T15:00:00Z"
    event = discord.from_history(message, context, guild_id="111", channel_id="222")
    payload = protobuf.to_message(event)
    data = MessageToDict(payload, preserving_proto_field_name=True)
    assert data["source"] == "history"
    assert data["webhook_id"] == "333"
    assert data["sent_at"] == "2026-12-17T11:12:34.120Z"
    assert data["edited_at"] == "2026-12-17T15:00:00Z"
    assert data["observation_id"] == data["aggregate_id"] == str(context.observation_id)
    assert data["event_id"] == str(context.event_id)
    assert not payload.HasField("aggregate_version")
    assert not payload.HasField("author_id")
    assert not payload.HasField("author_is_bot")


def test_gateway_changes(
    router: KafkaEventRouter,
    discord: DiscordObservationFactory,
    protobuf: ProtobufEventConvertor,
    context: ObservationContext,
) -> None:
    policy = replace(context, collect_text=True, content_available=True)
    channel = {"channel_id": "222", "guild_id": "111"}
    message_id = "18446744073709551615"
    message = {**channel, "id": message_id}
    update = discord.from_update({**message, "content": ""}, policy)
    deletion = discord.from_delete(message, context)
    bulk = discord.from_bulk_delete({**channel, "ids": [message_id, "2"]}, context)
    assert update is not None and deletion is not None and bulk is not None

    directory = Path(convertor.__file__).parent
    manifest = tomllib.loads((directory / "events.lock").read_text())
    for event in (update, deletion, bulk):
        assert router.route(event) == ("discord.collector.messages.v1", "111:222")
        payload = protobuf.to_message(event)
        assert manifest["events"]["v1"][payload.DESCRIPTOR.name] == {
            "source_context": "Collector",
            "event_type": event.event_type,
            "aggregate_type": "DiscordObservation",
        }
        data = MessageToDict(payload, preserving_proto_field_name=True)
        assert (
            data["observation_id"]
            == data["aggregate_id"]
            == str(context.observation_id)
        )
        assert data["event_id"] == str(context.event_id)
        assert data["source"] == "gateway"
        assert data["observed_at"] == data["accurate_at"] == "2026-12-18T00:00:00Z"
        assert "author_id" not in data and "edited_at" not in data
        assert data["guild_id"] == "111" and data["channel_id"] == "222"

    assert MessageToDict(protobuf.to_message(update))["content"] == {"text": ""}
    assert MessageToDict(protobuf.to_message(deletion))["messageId"] == message_id
    assert MessageToDict(protobuf.to_message(bulk))["messageIds"] == [message_id, "2"]
