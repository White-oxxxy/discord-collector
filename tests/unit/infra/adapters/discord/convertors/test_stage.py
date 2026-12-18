from src.infra.adapters.discord.context import ObservationContext
from src.infra.adapters.discord.convertors.stage import DiscordStageConvertor
from src.infra.adapters.discord.dto.stage import DiscordStageInstance


def test_stage_identity(context: ObservationContext) -> None:
    instance = DiscordStageInstance(
        guild_id="11", channel_id="33", id="44", topic="Эфир"
    )
    created = DiscordStageConvertor.from_create(instance, context)
    snapshot = DiscordStageConvertor.from_snapshot(instance, context)
    assert created.source == "gateway" and snapshot.source == "reconciliation"
    assert created.stage_instance_id == snapshot.stage_instance_id == "44"
    assert created.channel_id == snapshot.channel_id == "33"
    assert created.observed_at == snapshot.observed_at == context.observed_at
    assert created.aggregate_id == str(context.observation_id)
