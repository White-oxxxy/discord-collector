from dishka import Provider, Scope, provide

from src.infra.adapters.discord.factory import DiscordObservationFactory
from src.infra.adapters.discord.policies.message import MessageCollectionPolicy
from src.infra.adapters.discord.reaction_factory import DiscordReactionFactory
from src.infra.adapters.discord.validators.message import DiscordMessageValidator
from src.infra.adapters.discord.validators.reaction import DiscordReactionValidator


class DiscordProvider(Provider):
    message_validator = provide(DiscordMessageValidator, scope=Scope.APP)
    message_policy = provide(MessageCollectionPolicy, scope=Scope.APP)
    observation_factory = provide(DiscordObservationFactory, scope=Scope.APP)
    reaction_factory = provide(DiscordReactionFactory, scope=Scope.APP)
    reaction_validator = provide(DiscordReactionValidator, scope=Scope.APP)
