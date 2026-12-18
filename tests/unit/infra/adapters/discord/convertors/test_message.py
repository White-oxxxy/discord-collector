from src.infra.adapters.discord.context import ObservationContext
from src.infra.adapters.discord.convertors.message import DiscordMessageConvertor
from src.infra.adapters.discord.dto.message import (
    CollectedContent,
    CollectedMedia,
    DiscordAuthor,
    DiscordMessage,
)


def test_typed_message_sources(context: ObservationContext) -> None:
    message = DiscordMessage(
        guild_id="11",
        channel_id="22",
        id="33",
        type=7,
        timestamp=context.observed_at,
        author=DiscordAuthor(id="44", bot=True),
        content="unselected",
    )
    content = CollectedContent(
        text=None,
        media=(
            CollectedMedia(id="55", source="attachment", kind="image"),
            CollectedMedia(id="66", source="sticker", kind="sticker"),
        ),
    )
    convertor = DiscordMessageConvertor()
    gateway = convertor.from_gateway(message, context, content)
    history = convertor.from_history(message, context, content)
    update = convertor.from_update(message, context, content)

    assert gateway.source == update.source == "gateway"
    assert history.source == "history"
    for event in (gateway, history, update):
        assert event.message_id == message.id
        assert event.author_id == "44"
        assert event.content is not None
        assert event.content.text is None
        assert event.content.media is not None
        assert [(item.media_id, item.source) for item in event.content.media] == [
            ("55", "attachment"),
            ("66", "sticker"),
        ]
