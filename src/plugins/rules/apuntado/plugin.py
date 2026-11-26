from typing import Any
from src.core.rules.contracts import (
    Card,
    GameMode,
    GameResult,
    IGameModePlugin,
    ValidationResult,
)
from src.core.rules.hand_evaluator import HandEvaluator


class ReglaApuntadoPlugin(IGameModePlugin):
    MAX_LEFTOVER_POINTS: int = 4
    MAX_ACCUMULATED_POINTS: int = 101

    def __init__(self) -> None:
        self._evaluator = HandEvaluator()

    def get_mode(self) -> GameMode:
        return GameMode.APUNTADO

    def validate_close(self, state: dict[str, Any]) -> ValidationResult:
        raw_hand: list[str] = state.get("hand", [])
        cards = [Card.from_id(cid) for cid in raw_hand]
        if len(cards) != 11:
            return ValidationResult(
                valid=False,
                message="Se requieren 11 cartas para declarar cierre en Apuntado.",
            )
        partition = self._evaluator.find_exact_partition(cards, [3, 3, 3])
        if partition is None:
            return ValidationResult(
                valid=False,
                leftover_points=self._evaluator.calculate_leftover_points(cards),
                message="Cierre Apuntado inválido: se requieren exactamente 3 ternas válidas.",
            )
        groups, leftovers = partition
        min_leftover = min(c.points for c in leftovers)
        if min_leftover > self.MAX_LEFTOVER_POINTS:
            return ValidationResult(
                valid=False,
                combinations=[[c.id for c in g] for g in groups],
                leftover_points=min_leftover,
                message=f"Sobrante inválido ({min_leftover} pts): debe ser estrictamente menor a 5 puntos.",
            )
        return ValidationResult(
            valid=True,
            combinations=[[c.id for c in g] for g in groups],
            leftover_points=min_leftover,
            message=f"Cierre Apuntado válido: 3 ternas y sobrante de {min_leftover} pts (< 5).",
        )

    def calculate_penalty(self, hand: list[Card]) -> int:
        return self._evaluator.calculate_leftover_points(hand)

    def evaluate_victory(self, state: dict[str, Any]) -> GameResult:
        scores: dict[str, int] = state.get("accumulated_scores", {})
        if not scores:
            return GameResult(finished=False)
        exceeded = [pid for pid, pts in scores.items() if pts >= self.MAX_ACCUMULATED_POINTS]
        if exceeded:
            winner_id = min(scores.items(), key=lambda item: item[1])[0]
            return GameResult(
                finished=True,
                winner_id=winner_id,
                reason=f"Fin de partida Apuntado: jugador(es) alcanzaron >= {self.MAX_ACCUMULATED_POINTS} pts.",
            )
        return GameResult(finished=False)
