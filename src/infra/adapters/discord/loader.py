from typing import Any

from adaptix import DebugTrail, Provider, Retort
from adaptix.load_error import LoadError


class DiscordPayloadLoader:
    def __init__(self, kind: str, *, recipe: list[Provider]) -> None:
        self._kind = kind
        self._retort = Retort(debug_trail=DebugTrail.DISABLE, recipe=recipe)

    def load[T](self, payload: dict[str, Any], model: type[T]) -> T:
        try:
            return self._retort.load(payload, model)
        except LoadError:
            raise ValueError(f"Invalid Discord {self._kind}") from None
