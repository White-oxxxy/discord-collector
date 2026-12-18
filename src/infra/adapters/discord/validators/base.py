from dataclasses import replace
from datetime import UTC, datetime

from src.infra.adapters.discord.context import ObservationContext


class DiscordObservationValidator:
    @staticmethod
    def snowflake(value: object) -> str:
        if (
            not isinstance(value, str)
            or not value.isascii()
            or not value.isdecimal()
            or value.startswith("0")
            or len(value) > 20
            or int(value) >= 2**64
        ):
            raise ValueError("Invalid Discord snowflake")

        return value

    @staticmethod
    def utc(value: datetime) -> datetime:
        if value.utcoffset() is None:
            raise ValueError("Expected timezone-aware timestamp")

        return value.astimezone(UTC)

    @staticmethod
    def guild(actual: str, expected: str) -> None:
        if actual != expected:
            raise ValueError("Observation outside requested guild")

    @staticmethod
    def context(context: ObservationContext) -> ObservationContext:
        return replace(
            context, observed_at=DiscordObservationValidator.utc(context.observed_at)
        )
