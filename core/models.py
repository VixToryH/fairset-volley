from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Match:
    teams: dict
    p_a: float | None = None
    played_at: datetime = field(default_factory=lambda: datetime.now().astimezone())
    winner: str | None = None
    id: int | None = None

    @property
    def is_completed(self):
        return self.winner is not None

    def finish(self, winner):
        if self.is_completed:
            raise ValueError("Цей матч уже завершено.")

        if winner not in {"A", "B"}:
            raise ValueError("Переможець має бути командою 'A' або 'B'.")

        if not self.teams.get("A") or not self.teams.get("B"):
            raise ValueError("Для завершення матчу потрібні обидві команди.")

        self.winner = winner
        return self