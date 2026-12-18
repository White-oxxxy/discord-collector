from src.infra.adapters.discord.validators.base import DiscordObservationValidator


class DiscordStageValidator(DiscordObservationValidator):
    @staticmethod
    def topic(value: object) -> str:
        if not isinstance(value, str) or not value.strip() or len(value) > 120:
            raise ValueError("Invalid Discord Stage topic")
        return value
