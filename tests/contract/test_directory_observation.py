from dataclasses import replace
from datetime import timedelta
from uuid import uuid4

import pytest
from google.protobuf.json_format import MessageToDict

from src.infra.adapters.discord.context import ObservationContext
from src.infra.adapters.message_broker.integration_events.directory_observation import (
    GuildDirectorySyncObservedIntegrationEvent,
    GuildMemberAuditObservedIntegrationEvent,
    GuildMemberObservedIntegrationEvent,
    GuildRoleObservedIntegrationEvent,
    ObservedDiscordProfile,
    ObservedMemberProfile,
    ObservedMemberRoles,
    ObservedProfileText,
)
from src.infra.adapters.message_broker.integration_events.history_coverage import (
    CollectionCoverageChangedIntegrationEvent,
    HistoryGap,
    HistoryGapInterval,
)
from src.infra.adapters.message_broker.protobuf.convertor import ProtobufEventConvertor
from src.infra.adapters.message_broker.routing import KafkaEventRouter


@pytest.fixture
def member_update(
    context: ObservationContext,
) -> GuildMemberObservedIntegrationEvent:
    return GuildMemberObservedIntegrationEvent(
        event_id=context.event_id,
        observation_id=context.observation_id,
        aggregate_id=str(context.observation_id),
        guild_id="11",
        user_id="22",
        source="gateway",
        source_key="session-1:42",
        delivery="resume",
        observed_at=context.observed_at,
        accurate_at=context.observed_at + timedelta(days=1),
        stream_position=2**40,
        action="update",
    )


@pytest.mark.parametrize(
    "roles",
    [
        None,
        ObservedMemberRoles(role_ids=()),
        ObservedMemberRoles(role_ids=("33", "44")),
    ],
)
def test_member_update(
    router: KafkaEventRouter,
    protobuf: ProtobufEventConvertor,
    member_update: GuildMemberObservedIntegrationEvent,
    roles: ObservedMemberRoles | None,
) -> None:
    event = replace(member_update, roles=roles)

    assert router.route(event) == ("discord.collector.directory.v1", "11")

    message = protobuf.to_message(event)
    data = MessageToDict(
        message,
        preserving_proto_field_name=True,
        always_print_fields_with_no_presence=True,
    )

    assert data["observed_at"] == "2026-12-18T00:00:00Z"
    assert data["stream_position"] == str(event.stream_position)
    assert data["delivery"] == "resume"
    assert data.get("roles") == ({"role_ids": list(roles.role_ids)} if roles else None)
    assert "joined_at" not in data
    assert "discord_profile" not in data
    assert "member_profile" not in data
    assert "aggregate_version" not in data
    assert message == protobuf.to_message(replace(event))


def test_profiles_preserve_clear_omission_and_explicit_false(
    member_update: GuildMemberObservedIntegrationEvent,
    protobuf: ProtobufEventConvertor,
    router: KafkaEventRouter,
) -> None:
    event = replace(
        member_update,
        discord_profile=ObservedDiscordProfile(
            username="alice",
            global_name=ObservedProfileText(value=None),
            avatar_hash=ObservedProfileText(value="global-avatar"),
            is_bot=False,
        ),
        member_profile=ObservedMemberProfile(
            nickname=ObservedProfileText(value="Алиса"),
            avatar_hash=ObservedProfileText(value=None),
            banner_hash=ObservedProfileText(value="guild-banner"),
            occurred_at=member_update.observed_at - timedelta(seconds=1),
        ),
    )

    assert router.route(event) == ("discord.collector.directory.v1", "11")

    message = protobuf.to_message(event)
    restored = type(message).FromString(message.SerializeToString())
    data = MessageToDict(restored, preserving_proto_field_name=True)

    assert data["discord_profile"] == {
        "username": "alice",
        "global_name": {},
        "avatar_hash": {"value": "global-avatar"},
        "is_bot": False,
    }
    assert data["member_profile"] == {
        "nickname": {"value": "Алиса"},
        "avatar_hash": {},
        "banner_hash": {"value": "guild-banner"},
        "occurred_at": "2026-12-17T23:59:59Z",
    }
    assert "roles" not in data


@pytest.mark.parametrize(
    ("field", "profile", "expected"),
    [
        (
            "discord_profile",
            ObservedDiscordProfile(banner_hash=ObservedProfileText(value="a_global")),
            {"banner_hash": {"value": "a_global"}},
        ),
        (
            "member_profile",
            ObservedMemberProfile(nickname=ObservedProfileText(value=None)),
            {"nickname": {}},
        ),
    ],
)
def test_independent_profile_updates(
    member_update: GuildMemberObservedIntegrationEvent,
    protobuf: ProtobufEventConvertor,
    field: str,
    profile: ObservedDiscordProfile | ObservedMemberProfile,
    expected: dict[str, dict[str, str]],
) -> None:
    event = replace(member_update, **{field: profile})
    message = protobuf.to_message(event)
    data = MessageToDict(message, preserving_proto_field_name=True)

    assert data[field] == expected
    assert {"discord_profile", "member_profile"}.intersection(data) == {field}


def test_audit_role_delta(
    router: KafkaEventRouter,
    protobuf: ProtobufEventConvertor,
    context: ObservationContext,
) -> None:
    event = GuildMemberAuditObservedIntegrationEvent(
        event_id=context.event_id,
        observation_id=context.observation_id,
        aggregate_id=str(context.observation_id),
        guild_id="11",
        user_id="22",
        source="audit",
        source_key="11:55",
        delivery="import",
        observed_at=context.observed_at,
        accurate_at=context.observed_at,
        stream_position=1,
        audit_entry_id="55",
        audit_created_at=context.observed_at - timedelta(days=1),
        action="role_update",
        added_role_ids=("33",),
        removed_role_ids=("44",),
    )
    assert router.route(event) == ("discord.collector.directory.v1", "11")
    data = MessageToDict(protobuf.to_message(event), preserving_proto_field_name=True)
    assert data["audit_created_at"] != data["observed_at"]
    assert "occurred_at" not in data
    assert data["added_role_ids"] == ["33"]
    assert data["removed_role_ids"] == ["44"]


def test_directory_sync(
    router: KafkaEventRouter,
    protobuf: ProtobufEventConvertor,
    context: ObservationContext,
) -> None:
    sync_id = uuid4()
    role = GuildRoleObservedIntegrationEvent(
        event_id=context.event_id,
        observation_id=context.observation_id,
        aggregate_id=str(context.observation_id),
        guild_id="11",
        role_id="33",
        source="reconciliation",
        source_key=f"{sync_id}:33",
        delivery="import",
        observed_at=context.observed_at,
        accurate_at=context.observed_at,
        stream_position=2,
        sync_id=sync_id,
        action="snapshot",
        position=0,
        name="Модератор",
    )
    observation_id = uuid4()
    completed = GuildDirectorySyncObservedIntegrationEvent(
        event_id=uuid4(),
        observation_id=observation_id,
        aggregate_id=str(observation_id),
        guild_id="11",
        source="reconciliation",
        source_key=f"{sync_id}:completed",
        delivery="import",
        observed_at=context.observed_at,
        accurate_at=context.observed_at,
        stream_position=3,
        sync_id=sync_id,
        scope="roles",
        status="completed",
        item_count=1,
    )
    assert (
        router.route(role)
        == router.route(completed)
        == ("discord.collector.directory.v1", "11")
    )
    assert protobuf.to_message(role).HasField("position")
    assert MessageToDict(protobuf.to_message(completed))["syncId"] == str(sync_id)


def test_open_gap(
    router: KafkaEventRouter,
    protobuf: ProtobufEventConvertor,
    context: ObservationContext,
) -> None:
    now = context.observed_at
    event = CollectionCoverageChangedIntegrationEvent(
        event_id=context.event_id,
        aggregate_id=str(uuid4()),
        aggregate_version=1,
        guild_id="11",
        accurate_at=now,
        activity_family="membership",
        stream_position=0,
        tracking_started_at=now,
        checked_through_at=now,
        gap=HistoryGap(
            gap_id=uuid4(),
            reason="gateway_disconnect",
            status="open",
            opened_at=now,
            remaining=(HistoryGapInterval(start_at=now),),
        ),
    )
    assert router.route(event) == ("discord.collector.coverage.v1", "11")
    data = MessageToDict(protobuf.to_message(event), preserving_proto_field_name=True)
    assert data["stream_position"] == "0"
    assert data["gap"]["remaining"] == [{"start_at": data["tracking_started_at"]}]
