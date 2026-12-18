from dataclasses import dataclass


@dataclass(
    frozen=True,
    slots=True,
    kw_only=True,
)
class DiscordVoiceMember:
    guild_id: str
    user_id: str


@dataclass(
    frozen=True,
    slots=True,
    kw_only=True,
)
class DiscordVoiceConnection(DiscordVoiceMember):
    channel_id: str
    mute: bool
    deaf: bool
    self_mute: bool
    self_deaf: bool
    suppress: bool
