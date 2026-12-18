import tomllib
from pathlib import Path
from typing import Any

import pytest
from google.protobuf.json_format import MessageToDict

from src.infra.adapters.discord.context import ObservationContext
from src.infra.adapters.discord.reaction_factory import DiscordReactionFactory
from src.infra.adapters.message_broker.protobuf import convertor
from src.infra.adapters.message_broker.protobuf.convertor import ProtobufEventConvertor
from src.infra.adapters.message_broker.routing import KafkaEventRouter


def test_gateway_reactions(
    router: KafkaEventRouter,
    reactions: DiscordReactionFactory,
    protobuf: ProtobufEventConvertor,
    context: ObservationContext,
    addition: dict[str, Any],
) -> None:
    target = {"guild_id": "11", "channel_id": "22", "message_id": "33"}
    emoji = {"id": None, "name": "👩🏽‍💻"}
    removal = {**target, "emoji": emoji, "user_id": "44", "type": 0, "burst": False}
    events = {
        "reaction.added": reactions.from_add(addition, context),
        "reaction.removed": reactions.from_remove(removal, context),
        "reaction.cleared": reactions.from_remove_all(target, context),
        "reaction.emoji_cleared": reactions.from_remove_emoji(
            {**target, "emoji": emoji}, context
        ),
    }
    manifest = tomllib.loads(
        Path(convertor.__file__).with_name("events.lock").read_text()
    )
    for key, event in events.items():
        assert event is not None
        assert router.route(event) == ("discord.collector.messages.v1", "11:22")
        payload = protobuf.to_message(event)
        assert manifest["events"]["v1"][payload.DESCRIPTOR.name] == {
            "source_context": "Collector",
            "event_type": key,
            "aggregate_type": "DiscordObservation",
        }
        data = MessageToDict(payload, preserving_proto_field_name=True)
        assert data["source"] == "gateway"
        assert data["event_type"] == key
        assert target.items() <= data.items()
        assert "private" not in str(data)
        assert "burst_colors" not in data
        if key == "reaction.added":
            assert data["message_author_id"] == "66"
            assert data["reaction"] == {
                "user_id": "44",
                "emoji_key": {"kind": "custom", "value": "55"},
                "reaction_type": "burst",
            }
        elif key == "reaction.removed":
            assert data["reaction"] == {
                "user_id": "44",
                "emoji_key": {"kind": "unicode", "value": "👩🏽‍💻"},
                "reaction_type": "normal",
            }
        else:
            assert "reaction" not in data and "user_id" not in data
            if key == "reaction.emoji_cleared":
                assert data["emoji_key"] == {"kind": "unicode", "value": "👩🏽‍💻"}


@pytest.mark.parametrize("empty", [True, False])
def test_snapshot(
    router: KafkaEventRouter,
    reactions: DiscordReactionFactory,
    protobuf: ProtobufEventConvertor,
    context: ObservationContext,
    snapshot_message: dict[str, Any],
    pages: list[dict[str, Any]],
    empty: bool,
) -> None:
    if empty:
        snapshot_message["reactions"] = []
        pages.clear()

    event = reactions.from_snapshot(
        snapshot_message,
        context,
        guild_id="11",
        channel_id="22",
        message_id="33",
        pages=pages,
    )
    assert router.route(event) == ("discord.collector.messages.v1", "11:22")
    payload = protobuf.to_message(event)
    data = MessageToDict(
        payload,
        preserving_proto_field_name=True,
        always_print_fields_with_no_presence=True,
    )
    assert data["source"] == "reconciliation"
    assert data["event_type"] == "reaction.snapshot"
    assert data["complete"] is True
    assert len(data["reactions"]) == len(pages)
    assert "private" not in str(data)
