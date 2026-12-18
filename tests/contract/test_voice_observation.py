from typing import Any

from google.protobuf.json_format import MessageToDict

from src.infra.adapters.discord.context import ObservationContext
from src.infra.adapters.discord.voice_factory import DiscordVoiceFactory
from src.infra.adapters.message_broker.protobuf.convertor import ProtobufEventConvertor
from src.infra.adapters.message_broker.routing import KafkaEventRouter


def test_voice_observations(
    router: KafkaEventRouter,
    voice: DiscordVoiceFactory,
    context: ObservationContext,
    voice_state: dict[str, Any],
    protobuf: ProtobufEventConvertor,
) -> None:
    connected = voice.from_gateway(voice_state, context)
    snapshot = voice.from_snapshot(voice_state, context, guild_id="11")
    assert connected is not None
    for event, source in [(connected, "gateway"), (snapshot, "reconciliation")]:
        data = MessageToDict(
            protobuf.to_message(event), preserving_proto_field_name=True
        )
        assert data["source"] == source
        assert data["event_type"] == "voice.state_observed"
        assert data["connected"] is True
        assert (data["guild_id"], data["user_id"], data["channel_id"]) == (
            "11",
            "22",
            "33",
        )
        assert data["flags"] == {
            "muted": False,
            "deafened": True,
            "self_muted": True,
            "self_deafened": False,
            "suppressed": True,
        }
        assert (
            not {
                "session_id",
                "member",
                "request_to_speak_timestamp",
                "self_video",
                "self_stream",
                "occurred_at",
            }
            & data.keys()
        )
        assert "private" not in str(data)

    leave = voice.from_gateway(voice_state | {"channel_id": None}, context)
    assert leave is not None
    disconnected = MessageToDict(
        protobuf.to_message(leave), preserving_proto_field_name=True
    )
    assert disconnected["connected"] is False
    assert "channel_id" not in disconnected and "flags" not in disconnected
    gap = voice.from_interruption(context, guild_id="11", user_id="22")
    interrupted = MessageToDict(
        protobuf.to_message(gap), preserving_proto_field_name=True
    )
    assert interrupted["event_type"] == "voice.observation_interrupted"
    assert not {"connected", "channel_id", "flags"} & interrupted.keys()

    moved = voice.from_gateway(voice_state | {"channel_id": "55"}, context)
    assert moved is not None
    for event in (connected, snapshot, moved, leave, gap):
        assert router.route(event) == ("discord.collector.voice.v1", "11:22")
