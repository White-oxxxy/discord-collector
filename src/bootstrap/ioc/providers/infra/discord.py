from dishka import Provider, Scope, provide

from src.infra.adapters.discord.factory import DiscordObservationFactory
from src.infra.adapters.discord.policies.message import MessageCollectionPolicy
from src.infra.adapters.discord.reaction_factory import DiscordReactionFactory
from src.infra.adapters.discord.stage_factory import DiscordStageFactory
from src.infra.adapters.discord.validators.base import DiscordObservationValidator
from src.infra.adapters.discord.validators.message import DiscordMessageValidator
from src.infra.adapters.discord.validators.reaction import DiscordReactionValidator
from src.infra.adapters.discord.validators.stage import DiscordStageValidator
from src.infra.adapters.discord.voice_factory import DiscordVoiceFactory


class DiscordProvider(Provider):
    message_validator = provide(DiscordMessageValidator, scope=Scope.APP)
    message_policy = provide(MessageCollectionPolicy, scope=Scope.APP)
    observation_factory = provide(DiscordObservationFactory, scope=Scope.APP)
    reaction_factory = provide(DiscordReactionFactory, scope=Scope.APP)
    reaction_validator = provide(DiscordReactionValidator, scope=Scope.APP)
    voice_factory = provide(DiscordVoiceFactory, scope=Scope.APP)
    voice_validator = provide(DiscordObservationValidator, scope=Scope.APP)
    stage_factory = provide(DiscordStageFactory, scope=Scope.APP)
    stage_validator = provide(DiscordStageValidator, scope=Scope.APP)
