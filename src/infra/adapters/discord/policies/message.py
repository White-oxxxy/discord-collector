from pathlib import PurePath
from typing import Literal

from src.infra.adapters.discord.context import ObservationContext
from src.infra.adapters.discord.dto.message import (
    CollectedContent,
    CollectedMedia,
    DiscordAttachment,
    DiscordMessageUpdate,
)

_EPHEMERAL = 1 << 6


def _attachment_kind(attachment: DiscordAttachment) -> Literal["image", "gif"] | None:
    mime = (attachment.content_type or "").partition(";")[0].lower()
    suffix = PurePath(attachment.filename).suffix.lower()
    if mime == "image/gif" or (not mime and suffix == ".gif"):
        return "gif"
    if mime.startswith("image/") or (
        not mime and suffix in {".jpg", ".jpeg", ".png", ".webp", ".avif"}
    ):
        return "image"

    return None


class MessageCollectionPolicy:
    @staticmethod
    def accepts(*, has_guild: bool, flags: int) -> bool:
        return has_guild and not flags & _EPHEMERAL

    @staticmethod
    def excluded_fields(
        context: ObservationContext, *, webhook: bool, has_attachments: bool
    ) -> set[str]:
        excluded: set[str] = set()
        if webhook:
            excluded.add("author")
        if not context.content_available or not context.collect_text:
            excluded.add("content")
        if (
            not context.content_available
            or not context.collect_media
            or not has_attachments
        ):
            excluded.update(("attachments", "sticker_items"))

        return excluded

    @staticmethod
    def accepts_update(
        message: DiscordMessageUpdate,
        content: CollectedContent | None,
        *,
        timestamp_present: bool,
    ) -> bool:
        if timestamp_present:
            return message.edited_timestamp is not None

        return content is not None

    @staticmethod
    def collect(message: DiscordMessageUpdate) -> CollectedContent | None:
        if message.content is None and message.attachments is None:
            return None

        media = None
        if message.attachments is not None:
            items = [
                CollectedMedia(
                    id=attachment.id,
                    source="attachment",
                    kind=kind,
                    filename=attachment.filename,
                    content_type=attachment.content_type or None,
                )
                for attachment in message.attachments
                if (kind := _attachment_kind(attachment)) is not None
            ]
            items.extend(
                CollectedMedia(id=sticker.id, source="sticker", kind="sticker")
                for sticker in message.sticker_items
            )
            media = tuple(items)

        return CollectedContent(text=message.content, media=media)
