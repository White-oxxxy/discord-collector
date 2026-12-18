from typing import Any

import pytest

from src.infra.adapters.discord.context import ObservationContext
from src.infra.adapters.discord.reaction_factory import DiscordReactionFactory


def test_direct_messages(
    reactions: DiscordReactionFactory, context: ObservationContext
) -> None:
    assert reactions.from_add({}, context) is None
    assert reactions.from_remove({}, context) is None
    assert reactions.from_remove_all({}, context) is None
    assert reactions.from_remove_emoji({}, context) is None


@pytest.mark.parametrize(
    "changes",
    [
        {"guild_id": "0"},
        {"user_id": 123},
        {"message_author_id": "-2"},
        {"emoji": {"id": "0"}},
        {"type": True},
        {"type": 2},
        {"burst": False},
        {"burst": 1},
        {"emoji": {"id": None, "name": " "}},
        {"emoji": {"name": "x"}},
        {"emoji": None},
    ],
)
def test_invalid_addition(
    reactions: DiscordReactionFactory,
    context: ObservationContext,
    addition: dict[str, Any],
    changes: dict[str, Any],
) -> None:
    with pytest.raises(ValueError):
        reactions.from_add(addition | changes, context)


def test_pagination(
    reactions: DiscordReactionFactory,
    context: ObservationContext,
    snapshot_message: dict[str, Any],
    pages: list[dict[str, Any]],
) -> None:
    event = reactions.from_snapshot(
        snapshot_message,
        context,
        guild_id="11",
        channel_id="22",
        message_id="33",
        pages=pages,
    )
    assert event == reactions.from_snapshot(
        snapshot_message,
        context,
        guild_id="11",
        channel_id="22",
        message_id="33",
        pages=reversed(pages),
    )
    assert event.complete
    assert {(item.user_id, item.reaction_type) for item in event.reactions} == {
        ("44", "normal"),
        ("44", "burst"),
        ("77", "normal"),
    }
    assert all(item.emoji_key.value == "55" for item in event.reactions)


@pytest.mark.parametrize(
    "changes",
    [
        {"message_id": "34"},
        {"channel_id": "23"},
        {"type": 0},
        {"type": 3},
        {"emoji": {"id": "56"}},
        {"users": []},
        {"users": [{"id": "44"}, {"id": "45"}]},
        {"users": [{"id": "0"}]},
        {"users": [{"id": str(i + 1)} for i in range(101)]},
    ],
)
def test_invalid_page(
    reactions: DiscordReactionFactory,
    context: ObservationContext,
    snapshot_message: dict[str, Any],
    pages: list[dict[str, Any]],
    changes: dict[str, Any],
) -> None:
    pages[1].update(changes)
    with pytest.raises(ValueError):
        reactions.from_snapshot(
            snapshot_message,
            context,
            guild_id="11",
            channel_id="22",
            message_id="33",
            pages=pages,
        )


@pytest.mark.parametrize(
    "changes",
    [
        {"guild_id": "12"},
        {"id": "34"},
        {"channel_id": "23"},
        {"reactions": None},
        {"reactions": {}},
    ],
)
def test_invalid_message(
    reactions: DiscordReactionFactory,
    context: ObservationContext,
    changes: dict[str, Any],
) -> None:
    with pytest.raises(ValueError):
        reactions.from_snapshot(
            {"id": "33", "channel_id": "22", "reactions": []} | changes,
            context,
            guild_id="11",
            channel_id="22",
            message_id="33",
            pages=[],
        )


def test_missing_summary(
    reactions: DiscordReactionFactory, context: ObservationContext
) -> None:
    with pytest.raises(ValueError):
        reactions.from_snapshot(
            {"id": "33", "channel_id": "22"},
            context,
            guild_id="11",
            channel_id="22",
            message_id="33",
            pages=[],
        )


def test_incomplete_snapshot(
    reactions: DiscordReactionFactory,
    context: ObservationContext,
    snapshot_message: dict[str, Any],
    pages: list[dict[str, Any]],
) -> None:
    with pytest.raises(ValueError, match="counts"):
        reactions.from_snapshot(
            snapshot_message,
            context,
            guild_id="11",
            channel_id="22",
            message_id="33",
            pages=pages[:-1],
        )


@pytest.mark.parametrize(
    "changes",
    [
        {"count": 4},
        {"count_details": {"normal": 4, "burst": -1}},
        {"count_details": {"normal": 3}},
    ],
)
def test_invalid_totals(
    reactions: DiscordReactionFactory,
    context: ObservationContext,
    snapshot_message: dict[str, Any],
    pages: list[dict[str, Any]],
    changes: dict[str, Any],
) -> None:
    snapshot_message["reactions"][0].update(changes)
    with pytest.raises(ValueError):
        reactions.from_snapshot(
            snapshot_message,
            context,
            guild_id="11",
            channel_id="22",
            message_id="33",
            pages=pages,
        )
