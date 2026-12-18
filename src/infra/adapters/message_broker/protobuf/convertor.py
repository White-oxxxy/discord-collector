from pathlib import Path

from adaptix import Chain, Retort, dumper
from google.protobuf import timestamp_pb2
from google.protobuf.descriptor_pb2 import FileDescriptorSet
from google.protobuf.descriptor_pool import DescriptorPool
from google.protobuf.json_format import ParseDict
from google.protobuf.message import Message
from google.protobuf.message_factory import GetMessageClass

from src.infra.adapters.message_broker.integration_events.base import (
    BaseIntegrationEvent,
)


class ProtobufEventConvertor:
    def __init__(self) -> None:
        self._retort = Retort(recipe=[dumper(tuple, list, chain=Chain.LAST)])
        self._pool = DescriptorPool()
        self._pool.AddSerializedFile(timestamp_pb2.DESCRIPTOR.serialized_pb)
        descriptor = Path(__file__).with_name("events.pb").read_bytes()
        for schema in FileDescriptorSet.FromString(descriptor).file:
            self._pool.Add(schema)

    def to_message(self, event: BaseIntegrationEvent) -> Message:
        name = f"discord.events.v{event.event_version}.{type(event).__name__}"
        message_type = GetMessageClass(self._pool.FindMessageTypeByName(name))
        data = self._retort.dump(event)
        content = data.get("content")
        if isinstance(content, dict) and content.get("media") is not None:
            content["media"] = {"items": content["media"]}

        return ParseDict(data, message_type())
