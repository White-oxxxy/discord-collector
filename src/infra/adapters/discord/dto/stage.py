from dataclasses import dataclass, field


@dataclass(
    frozen=True,
    slots=True,
    kw_only=True,
)
class DiscordStageRef:
    guild_id: str
    channel_id: str
    id: str


@dataclass(
    frozen=True,
    slots=True,
    kw_only=True,
)
class DiscordStageInstance(DiscordStageRef):
    topic: str = field(repr=False)
