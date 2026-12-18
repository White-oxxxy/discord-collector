from dishka import Provider, Scope, provide

from src.infra.adapters.discord.convertors.message import DiscordMessageConvertor
from src.infra.adapters.discord.convertors.reaction import DiscordReactionConvertor
from src.infra.adapters.discord.convertors.stage import DiscordStageConvertor
from src.infra.adapters.discord.convertors.voice import DiscordVoiceConvertor
from src.infra.adapters.message_broker.protobuf.convertor import ProtobufEventConvertor


class ConvertorsProvider(Provider):
    discord_message = provide(DiscordMessageConvertor, scope=Scope.APP)
    protobuf_event = provide(ProtobufEventConvertor, scope=Scope.APP)
    discord_reaction = provide(DiscordReactionConvertor, scope=Scope.APP)
    discord_voice = provide(DiscordVoiceConvertor, scope=Scope.APP)
    discord_stage = provide(DiscordStageConvertor, scope=Scope.APP)
