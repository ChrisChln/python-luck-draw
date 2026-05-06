from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Iterable


class LotteryError(ValueError):
    """Raised when lottery input or draw rules are invalid."""


def normalize_participants(raw_participants: Iterable[str]) -> list[str]:
    participants: list[str] = []
    seen: set[str] = set()

    for raw_name in raw_participants:
        name = raw_name.strip()
        if not name:
            continue

        normalized_key = name.casefold()
        if normalized_key in seen:
            raise LotteryError(f"Duplicate participant: {name}")

        seen.add(normalized_key)
        participants.append(name)

    if not participants:
        raise LotteryError("At least one participant is required")

    return participants


@dataclass
class LotteryPool:
    participants: Iterable[str]
    seed: int | None = None
    _rng: random.Random = field(init=False, repr=False)
    _remaining: list[str] = field(init=False, repr=False)
    _winners: list[str] = field(default_factory=list, init=False, repr=False)

    def __post_init__(self) -> None:
        self._participants = normalize_participants(self.participants)
        self._rng = random.Random(self.seed)
        self.reset()

    @property
    def remaining_count(self) -> int:
        return len(self._remaining)

    @property
    def total_count(self) -> int:
        return len(self._participants)

    @property
    def winners(self) -> list[str]:
        return list(self._winners)

    def draw(self, count: int) -> list[str]:
        if count <= 0:
            raise LotteryError("Draw count must be greater than zero")

        if count > len(self._remaining):
            raise LotteryError("There are not enough participants remaining")

        winners = self._rng.sample(self._remaining, count)
        winner_set = set(winners)
        self._remaining = [name for name in self._remaining if name not in winner_set]
        self._winners.extend(winners)
        return winners

    def reset(self) -> None:
        self._remaining = list(self._participants)
        self._winners = []

