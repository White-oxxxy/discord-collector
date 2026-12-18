from dishka import Provider, Scope, provide

from src.infra.adapters.message_broker.routing import KafkaEventRouter


class MessageBrokerProvider(Provider):
    router = provide(KafkaEventRouter, scope=Scope.APP)
