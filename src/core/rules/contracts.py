from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class GameMode(str, Enum):
    CLASICA = "CLASICA"
    APUNTADO = "APUNTADO"


@dataclass(frozen=True)
class Card:
    rank: int  # 1 (As) .. 13 (K)
    suit: str  # 'P' (Picas), 'C' (Corazones), 'D' (Diamantes), 'T' (Tréboles)

    @property
    def id(self) -> str:
        return f"{self.rank}-{self.suit}"

    @property
    def points(self) -> int:
        # En Apuntado: As=1, 2..10=valor nominal, J/Q/K=10
        return min(self.rank, 10)

    @classmethod
    def from_id(cls, card_id: str) -> "Card":
        rank_str, suit = card_id.split("-")
        return cls(rank=int(rank_str), suit=suit)


@dataclass
class ValidationResult:
    valid: bool
    combinations: list[list[str]] = field(default_factory=list)
    leftover_points: int = 0
    message: str = ""


@dataclass
class GameResult:
    finished: bool
    winner_id: str | None = None
    reason: str = ""


class IGameModePlugin(ABC):
    @abstractmethod
    def get_mode(self) -> GameMode:
        raise NotImplementedError

    @abstractmethod
    def validate_close(self, state: dict[str, Any]) -> ValidationResult:
        raise NotImplementedError

    @abstractmethod
    def calculate_penalty(self, hand: list[Card]) -> int:
        raise NotImplementedError

    @abstractmethod
    def evaluate_victory(self, state: dict[str, Any]) -> GameResult:
        raise NotImplementedError
