from typing import Any

from google.protobuf.json_format import MessageToDict

from src.infra.adapters.discord.context import ObservationContext
from src.infra.adapters.discord.stage_factory import DiscordStageFactory
from src.infra.adapters.message_broker.protobuf.convertor import ProtobufEventConvertor
from src.infra.adapters.message_broker.routing import KafkaEventRouter


def test_stage_observations(
    router: KafkaEventRouter,
    stage: DiscordStageFactory,
    context: ObservationContext,
    stage_instance: dict[str, Any],
    protobuf: ProtobufEventConvertor,
) -> None:
    cases = [
        (
            stage.from_create(stage_instance, context),
            "stage.instance_observed",
            "gateway",
        ),
        (
            stage.from_snapshot(stage_instance, context, guild_id="11"),
            "stage.instance_observed",
            "reconciliation",
        ),
        (stage.from_update(stage_instance, context), "stage.updated", "gateway"),
        (stage.from_delete(stage_instance, context), "stage.deleted", "gateway"),
    ]
    for event, key, source in cases:
        assert router.route(event) == ("discord.collector.stage.v1", "11:44")
        data = MessageToDict(
            protobuf.to_message(event), preserving_proto_field_name=True
        )
        assert data["source"] == source
        assert data["event_type"] == key
        assert (data["guild_id"], data["channel_id"], data["stage_instance_id"]) == (
            "11",
            "33",
            "44",
        )
        assert (
            not {"guild_scheduled_event_id", "privacy_level", "occurred_at"}
            & data.keys()
        )
        if key == "stage.deleted":
            assert "topic" not in data
        else:
            assert data["topic"] == "Вопросы"
