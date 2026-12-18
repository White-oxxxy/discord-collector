from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal


@dataclass(
    frozen=True,
    slots=True,
    kw_only=True,
)
class DiscordAuthor:
    id: str
    bot: bool = False


@dataclass(
    frozen=True,
    slots=True,
    kw_only=True,
)
class DiscordAttachment:
    id: str
    filename: str
    content_type: str | None = None


@dataclass(
    frozen=True,
    slots=True,
    kw_only=True,
)
class DiscordSticker:
    id: str


@dataclass(
    frozen=True,
    slots=True,
    kw_only=True,
)
class DiscordChannel:
    guild_id: str
    channel_id: str


@dataclass(
    frozen=True,
    slots=True,
    kw_only=True,
)
class DiscordMessageRef(DiscordChannel):
    id: str


@dataclass(
    frozen=True,
    slots=True,
    kw_only=True,
)
class DiscordBulkDeletion(DiscordChannel):
    ids: tuple[str, ...]


@dataclass(
    frozen=True,
    slots=True,
    kw_only=True,
)
class DiscordMessageUpdate(DiscordMessageRef):
    edited_timestamp: datetime | None = None
    author: DiscordAuthor | None = None
    webhook_id: str | None = None
    content: str | None = field(default=None, repr=False)
    attachments: tuple[DiscordAttachment, ...] | None = field(default=None, repr=False)
    sticker_items: tuple[DiscordSticker, ...] = ()


@dataclass(
    frozen=True,
    slots=True,
    kw_only=True,
)
class DiscordMessage(DiscordMessageUpdate):
    type: int
    timestamp: datetime


@dataclass(
    frozen=True,
    slots=True,
    kw_only=True,
)
class CollectedMedia:
    id: str
    kind: Literal["image", "gif", "sticker"]
    source: Literal["attachment", "sticker"]
    filename: str | None = None
    content_type: str | None = None


@dataclass(
    frozen=True,
    slots=True,
    kw_only=True,
)
class CollectedContent:
    text: str | None = field(repr=False)
    media: tuple[CollectedMedia, ...] | None
