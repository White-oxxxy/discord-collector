from src.infra.adapters.discord.context import ObservationContext
from src.infra.adapters.discord.convertors.reaction import DiscordReactionConvertor
from src.infra.adapters.discord.dto.reaction import (
    DiscordEmoji,
    DiscordReactionAddition,
    DiscordReactionUser,
)
from src.infra.adapters.message_broker.integration_events.reaction_observation import (
    ObservedEmoji,
    ObservedReaction,
)


def test_addition(context: ObservationContext) -> None:
    dto = DiscordReactionAddition(
        guild_id="11",
        channel_id="22",
        message_id="33",
        user_id="44",
        burst=True,
        type=1,
        emoji=DiscordEmoji(id="55"),
    )
    event = DiscordReactionConvertor.from_add(dto, context)
    assert event.reaction == ObservedReaction(
        user_id="44",
        reaction_type="burst",
        emoji_key=ObservedEmoji(kind="custom", value="55"),
    )
    assert event.message_author_id is None
    assert event.observation_id == context.observation_id
    assert event.aggregate_id == str(context.observation_id)
    assert event.accurate_at == event.observed_at == context.observed_at


def test_reaction_user() -> None:
    reaction = DiscordReactionConvertor.from_user(
        DiscordReactionUser(id="44"), DiscordEmoji(id=None, name="👩🏽‍💻"), 0
    )
    assert reaction == ObservedReaction(
        user_id="44",
        reaction_type="normal",
        emoji_key=ObservedEmoji(kind="unicode", value="👩🏽‍💻"),
    )
