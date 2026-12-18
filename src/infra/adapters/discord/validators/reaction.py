from src.infra.adapters.discord.dto.reaction import (
    DiscordEmoji,
    DiscordReactionChange,
    DiscordReactionPage,
    DiscordReactionSnapshot,
)
from src.infra.adapters.discord.validators.base import DiscordObservationValidator


class DiscordReactionValidator(DiscordObservationValidator):
    @staticmethod
    def reaction_type(value: object) -> int:
        if type(value) is not int or value not in (0, 1):
            raise ValueError("Invalid Discord reaction type")
        return value

    def emoji(self, emoji: DiscordEmoji) -> str:
        if emoji.id is not None:
            return "custom:" + self.snowflake(emoji.id)
        if not emoji.name or not emoji.name.strip():
            raise ValueError("Missing Unicode emoji")
        return "unicode:" + emoji.name

    def change(self, change: DiscordReactionChange) -> None:
        self.emoji(change.emoji)
        if change.burst != bool(change.type):
            raise ValueError("Inconsistent Discord reaction type")

    def snapshot(
        self,
        snapshot: DiscordReactionSnapshot,
        pages: tuple[DiscordReactionPage, ...],
        *,
        guild_id: str,
        channel_id: str,
        message_id: str,
    ) -> None:
        if (snapshot.guild_id, snapshot.channel_id, snapshot.id) != (
            guild_id,
            channel_id,
            message_id,
        ):
            raise ValueError("Reaction snapshot outside requested message")

        expected: dict[tuple[str, int], int] = {}
        for summary in snapshot.reactions:
            key = self.emoji(summary.emoji)
            counts = summary.count_details
            if (
                (key, 0) in expected
                or min(counts.normal, counts.burst) < 0
                or summary.count != counts.normal + counts.burst
            ):
                raise ValueError("Invalid Discord reaction counts")
            expected[key, 0] = counts.normal
            expected[key, 1] = counts.burst

        seen: set[tuple[str, int, str]] = set()
        for page in pages:
            if (page.channel_id, page.message_id) != (channel_id, message_id) or len(
                page.users
            ) > 100:
                raise ValueError("Invalid Discord reaction page")
            group = self.emoji(page.emoji), page.type
            if group not in expected:
                raise ValueError("Unexpected Discord emoji")
            for user in page.users:
                identity = (*group, user.id)
                if identity in seen:
                    raise ValueError("Duplicate Discord reaction")
                seen.add(identity)
                expected[group] -= 1

        if any(expected.values()):
            raise ValueError("Discord reaction counts do not match pages")
