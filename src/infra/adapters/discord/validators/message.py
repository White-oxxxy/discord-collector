from src.infra.adapters.discord.dto.message import DiscordMessage
from src.infra.adapters.discord.validators.base import DiscordObservationValidator


class DiscordMessageValidator(DiscordObservationValidator):
    @staticmethod
    def message_type(value: object) -> int:
        if type(value) is not int or not 0 <= value < 2**32:
            raise ValueError("Invalid Discord message type")

        return value

    def message_ids(self, values: object) -> tuple[str, ...]:
        if not isinstance(values, list) or not values:
            raise ValueError("Expected a non-empty list of message IDs")

        return tuple(map(self.snowflake, values))

    @staticmethod
    def validate(message: DiscordMessage) -> None:
        if message.author is None and message.webhook_id is None:
            raise ValueError("Missing Discord author")

        if (
            message.edited_timestamp is not None
            and message.edited_timestamp < message.timestamp
        ):
            raise ValueError("Edit precedes message creation")

    @staticmethod
    def validate_history(
        message: DiscordMessage, *, guild_id: str, channel_id: str
    ) -> None:
        if message.guild_id != guild_id or message.channel_id != channel_id:
            raise ValueError("Message outside requested guild channel")
