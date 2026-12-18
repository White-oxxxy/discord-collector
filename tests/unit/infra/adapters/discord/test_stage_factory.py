from typing import Any

import pytest

from src.infra.adapters.discord.context import ObservationContext
from src.infra.adapters.discord.stage_factory import DiscordStageFactory


@pytest.mark.parametrize("topic", ["", "  ", "x" * 121, None, 42])
def test_invalid_topic(
    stage: DiscordStageFactory,
    context: ObservationContext,
    stage_instance: dict[str, Any],
    topic: object,
) -> None:
    with pytest.raises(ValueError):
        stage.from_update(stage_instance | {"topic": topic}, context)


def test_stage_snapshot(
    stage: DiscordStageFactory,
    context: ObservationContext,
    stage_instance: dict[str, Any],
) -> None:
    stage_instance["topic"] = "я" * 120
    snapshot = stage.from_snapshot(stage_instance, context, guild_id="11")
    assert snapshot.topic == stage_instance["topic"]
    with pytest.raises(ValueError, match="outside requested"):
        stage.from_snapshot(stage_instance, context, guild_id="99")


@pytest.mark.parametrize("field", ["guild_id", "channel_id", "id", "topic"])
def test_missing_fields(
    stage: DiscordStageFactory,
    context: ObservationContext,
    stage_instance: dict[str, Any],
    field: str,
) -> None:
    del stage_instance[field]
    with pytest.raises(ValueError):
        stage.from_create(stage_instance, context)


def test_delete_without_topic(
    stage: DiscordStageFactory,
    context: ObservationContext,
    stage_instance: dict[str, Any],
) -> None:
    del stage_instance["topic"]
    event = stage.from_delete(stage_instance, context)
    assert event.stage_instance_id == "44"
