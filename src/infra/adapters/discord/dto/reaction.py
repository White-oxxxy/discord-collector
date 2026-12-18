from dataclasses import dataclass


@dataclass(
    frozen=True,
    slots=True,
    kw_only=True,
)
class DiscordEmoji:
    id: str | None
    name: str | None = None


@dataclass(
    frozen=True,
    slots=True,
    kw_only=True,
)
class DiscordReactionTarget:
    guild_id: str
    channel_id: str
    message_id: str


@dataclass(
    frozen=True,
    slots=True,
    kw_only=True,
)
class DiscordEmojiTarget(DiscordReactionTarget):
    emoji: DiscordEmoji


@dataclass(
    frozen=True,
    slots=True,
    kw_only=True,
)
class DiscordReactionChange(DiscordEmojiTarget):
    user_id: str
    type: int
    burst: bool


@dataclass(
    frozen=True,
    slots=True,
    kw_only=True,
)
class DiscordReactionAddition(DiscordReactionChange):
    message_author_id: str | None = None


@dataclass(
    frozen=True,
    slots=True,
    kw_only=True,
)
class DiscordReactionCounts:
    normal: int
    burst: int


@dataclass(
    frozen=True,
    slots=True,
    kw_only=True,
)
class DiscordReactionSummary:
    count: int
    count_details: DiscordReactionCounts
    emoji: DiscordEmoji


@dataclass(
    frozen=True,
    slots=True,
    kw_only=True,
)
class DiscordReactionSnapshot:
    guild_id: str
    channel_id: str
    id: str
    reactions: tuple[DiscordReactionSummary, ...]


@dataclass(
    frozen=True,
    slots=True,
    kw_only=True,
)
class DiscordReactionUser:
    id: str


@dataclass(
    frozen=True,
    slots=True,
    kw_only=True,
)
class DiscordReactionPage:
    channel_id: str
    message_id: str
    emoji: DiscordEmoji
    type: int
    users: tuple[DiscordReactionUser, ...]
