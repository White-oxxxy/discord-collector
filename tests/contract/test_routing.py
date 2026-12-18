from dataclasses import replace
from typing import Any
from uuid import uuid4

import pytest

from src.infra.adapters.discord.context import ObservationContext
from src.infra.adapters.discord.factory import DiscordObservationFactory
from src.infra.adapters.discord.reaction_factory import DiscordReactionFactory
from src.infra.adapters.message_broker.routing import (
    KafkaEventRouter,
    KafkaRoutingError,
)


def test_reactions_and_bulk_delete_share_channel(
    router: KafkaEventRouter,
    discord: DiscordObservationFactory,
    reactions: DiscordReactionFactory,
    addition: dict[str, Any],
    context: ObservationContext,
) -> None:
    reaction = reactions.from_add(addition, context)
    assert reaction is not None
    bulk = discord.from_bulk_delete(
        {"guild_id": "11", "channel_id": "22", "ids": ["33", "34"]},
        replace(context, event_id=uuid4(), observation_id=uuid4()),
    )
    assert bulk is not None
    assert router.route(bulk) == router.route(reaction)
    assert router.route(replace(bulk, guild_id="12")) != router.route(reaction)
    assert router.route(replace(bulk, channel_id="23")) != router.route(reaction)


def test_unknown_version_or_missing_key_is_rejected(
    router: KafkaEventRouter,
    discord: DiscordObservationFactory,
    message: dict[str, Any],
    context: ObservationContext,
) -> None:
    event = discord.from_gateway(message, context)
    assert event is not None
    with pytest.raises(KafkaRoutingError, match="Unknown event"):
        router.route(replace(event, event_version=2))
    with pytest.raises(KafkaRoutingError, match="channel_id"):
        router.route(replace(event, channel_id=""))
