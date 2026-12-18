from dishka import AsyncContainer, make_async_container

from src.bootstrap.ioc.providers.infra.convertors import ConvertorsProvider
from src.bootstrap.ioc.providers.infra.discord import DiscordProvider
from src.bootstrap.ioc.providers.infra.message_broker import MessageBrokerProvider


def create_container() -> AsyncContainer:
    return make_async_container(
        ConvertorsProvider(), DiscordProvider(), MessageBrokerProvider()
    )
