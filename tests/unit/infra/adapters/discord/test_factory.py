from dataclasses import replace
from datetime import UTC, datetime
from typing import Any

import pytest

from src.infra.adapters.discord.context import ObservationContext
from src.infra.adapters.discord.factory import DiscordObservationFactory
from src.infra.adapters.message_broker.integration_events.message import ObservedContent


@pytest.mark.parametrize("kind", [0, 7, 19, 21, 999])
def test_all_message_types(
    discord: DiscordObservationFactory,
    message: dict[str, Any],
    context: ObservationContext,
    kind: int,
) -> None:
    message["type"] = kind
    observed = discord.from_gateway(message, context)
    assert observed is not None
    assert observed.message_type == kind
    assert observed.message_id == message["id"]
    assert observed.author_is_bot is False
    assert observed.sent_at == datetime(2026, 12, 17, 11, 12, 34, 120000, tzinfo=UTC)
    assert observed.observed_at == context.observed_at
    assert observed.aggregate_id == str(context.observation_id)
    assert observed.event_id == context.event_id
    assert discord.from_gateway(message, context) == observed
    assert observed.content is None


def test_private_and_ephemeral_messages(
    discord: DiscordObservationFactory,
    message: dict[str, Any],
    context: ObservationContext,
) -> None:
    assert discord.from_gateway(dict(message, flags=64), context) is None
    del message["guild_id"]
    assert discord.from_gateway(message, context) is None


def test_history_scope(
    discord: DiscordObservationFactory,
    message: dict[str, Any],
    context: ObservationContext,
) -> None:
    del message["guild_id"]
    message["edited_timestamp"] = "2026-12-17T15:00:00Z"
    event = discord.from_history(message, context, guild_id="111", channel_id="222")
    assert event.guild_id == "111"
    assert event.source == "history"
    assert event.edited_at == datetime(2026, 12, 17, 15, tzinfo=UTC)
    with pytest.raises(ValueError):
        discord.from_history(message, context, guild_id="111", channel_id="333")
    with pytest.raises(ValueError):
        discord.from_history(
            dict(message, guild_id="444"), context, guild_id="111", channel_id="222"
        )


def test_webhook_is_not_a_user(
    discord: DiscordObservationFactory,
    message: dict[str, Any],
    context: ObservationContext,
) -> None:
    message["author"]["bot"] = True
    bot = discord.from_gateway(message, context)
    assert bot is not None and bot.author_is_bot is True
    message["webhook_id"] = "333"
    event = discord.from_gateway(message, context)
    assert event is not None and event.webhook_id == "333"
    assert event.author_id is None and event.author_is_bot is None


def test_collection_policy(
    discord: DiscordObservationFactory,
    message: dict[str, Any],
    context: ObservationContext,
) -> None:
    message["content"] = "private"
    for policy in (
        replace(context, collect_text=True, collect_media=True),
        replace(context, content_available=True),
    ):
        event = discord.from_gateway(message, policy)
        assert event is not None and event.content is None

    policy = replace(context, content_available=True, collect_media=True)
    visible = discord.from_gateway(message, policy)
    assert visible is not None
    assert visible.content == ObservedContent(media=())


@pytest.mark.parametrize("value", [0, "0", "01", "-1", "18446744073709551616", "abc"])
def test_invalid_snowflake(
    discord: DiscordObservationFactory,
    message: dict[str, Any],
    context: ObservationContext,
    value: object,
) -> None:
    with pytest.raises(ValueError, match="snowflake"):
        discord.from_gateway(dict(message, id=value), context)


@pytest.mark.parametrize(
    ("field", "value", "error"),
    [
        ("type", -1, "message type"),
        ("type", True, "message type"),
        ("type", 2**32, "message type"),
        ("timestamp", "2026-12-17T11:00:00", "timezone-aware"),
        ("edited_timestamp", "2026-12-17T11:00:00Z", "precedes"),
    ],
)
def test_invalid_message_metadata(
    discord: DiscordObservationFactory,
    message: dict[str, Any],
    context: ObservationContext,
    field: str,
    value: object,
    error: str,
) -> None:
    message[field] = value
    with pytest.raises(ValueError, match=error):
        discord.from_gateway(message, context)


def test_partial_update_preserves_presence(
    discord: DiscordObservationFactory, context: ObservationContext
) -> None:
    policy = replace(
        context, content_available=True, collect_text=True, collect_media=True
    )
    ids = {"id": "1", "channel_id": "2", "guild_id": "3"}
    text = discord.from_update({**ids, "content": ""}, policy)
    media = discord.from_update({**ids, "attachments": []}, policy)
    assert text is not None and text.content == ObservedContent(text="")
    assert text.author_id is None and text.edited_at is None
    assert media is not None and media.content == ObservedContent(media=())
    assert discord.from_update({**ids, "pinned": True}, policy) is None
    assert discord.from_update({**ids, "content": "private"}, context) is None


def test_update_without_content_access(
    discord: DiscordObservationFactory,
    context: ObservationContext,
    message: dict[str, Any],
) -> None:
    message["edited_timestamp"] = "2026-12-17T17:00:00+03:00"
    event = discord.from_update(message, context)
    assert event is not None and event.content is None
    assert event.author_id == "333"
    assert event.edited_at == datetime(2026, 12, 17, 14, tzinfo=UTC)
    message["webhook_id"] = "333"
    webhook = discord.from_update(message, context)
    assert webhook is not None and webhook.author_id is None


@pytest.mark.parametrize("extra", [{}, {"guild_id": "1", "flags": 64}])
def test_ignore_non_guild_changes(
    discord: DiscordObservationFactory,
    context: ObservationContext,
    extra: dict[str, Any],
) -> None:
    assert discord.from_update(extra, context) is None
    assert discord.from_delete(extra, context) is None
    assert discord.from_bulk_delete(extra, context) is None


@pytest.mark.parametrize("ids", [[], "123", ["1", "0"], ["1", 2]])
def test_invalid_bulk_deletion(
    discord: DiscordObservationFactory, context: ObservationContext, ids: object
) -> None:
    with pytest.raises(ValueError):
        discord.from_bulk_delete(
            {"ids": ids, "guild_id": "1", "channel_id": "2"}, context
        )


def test_never_edited_message_is_not_an_edit(
    discord: DiscordObservationFactory,
    context: ObservationContext,
    message: dict[str, Any],
) -> None:
    policy = replace(
        context, content_available=True, collect_text=True, collect_media=True
    )
    message["pinned"] = True
    assert message["edited_timestamp"] is None
    assert discord.from_update(message, policy) is None


def test_unavailable_fields_are_skipped_before_loading(
    discord: DiscordObservationFactory,
    context: ObservationContext,
    message: dict[str, Any],
) -> None:
    message["content"] = {"invalid": "private"}
    message["attachments"] = [{"id": "invalid"}]
    event = discord.from_gateway(message, context)
    assert event is not None and event.content is None
    assert message["content"] == {"invalid": "private"}
    assert message["attachments"] == [{"id": "invalid"}]
    with pytest.raises(ValueError, match="Invalid Discord message") as error:
        discord.from_gateway(
            message, replace(context, content_available=True, collect_text=True)
        )
    assert "private" not in str(error.value)


def test_history_does_not_mutate_input(
    discord: DiscordObservationFactory,
    context: ObservationContext,
    message: dict[str, Any],
) -> None:
    del message["guild_id"]
    discord.from_history(message, context, guild_id="111", channel_id="222")
    assert "guild_id" not in message
    with pytest.raises(ValueError, match="outside requested"):
        discord.from_history(
            dict(message, flags=64), context, guild_id="111", channel_id="222"
        )


def test_missing_author_requires_webhook(
    discord: DiscordObservationFactory,
    context: ObservationContext,
    message: dict[str, Any],
) -> None:
    del message["author"]
    with pytest.raises(ValueError, match="Missing Discord author"):
        discord.from_gateway(message, context)
    event = discord.from_gateway(dict(message, webhook_id="444"), context)
    assert event is not None and event.author_id is None and event.webhook_id == "444"
