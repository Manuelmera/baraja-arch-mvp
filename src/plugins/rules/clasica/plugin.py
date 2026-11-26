from typing import Any
from src.core.rules.contracts import (
    Card,
    GameMode,
    GameResult,
    IGameModePlugin,
    ValidationResult,
)
from src.core.rules.hand_evaluator import HandEvaluator


class ReglaClasicaPlugin(IGameModePlugin):
    def __init__(self) -> None:
        self._evaluator = HandEvaluator()

    def get_mode(self) -> GameMode:
        return GameMode.CLASICA

    def validate_close(self, state: dict[str, Any]) -> ValidationResult:
        raw_hand: list[str] = state.get("hand", [])
        cards = [Card.from_id(cid) for cid in raw_hand]
        if len(cards) != 11:
            return ValidationResult(
                valid=False,
                message="Se requieren exactamente 11 cartas en mano para cerrar (10 agrupadas + 1 descarte).",
            )
        partition = self._evaluator.find_exact_partition(cards, [4, 3, 3])
        if partition is None:
            return ValidationResult(
                valid=False,
                leftover_points=self._evaluator.calculate_leftover_points(cards),
                message="Cierre Clásico inválido: requiere 1 cuarta, 2 ternas y 1 carta de descarte.",
            )
        groups, discard = partition
        formatted = [[c.id for c in g] for g in groups]
        return ValidationResult(
            valid=True,
            combinations=formatted,
            leftover_points=0,
            message=f"Cierre Clásico válido (4-3-3) con descarte {discard[0].id}.",
        )

    def calculate_penalty(self, hand: list[Card]) -> int:
        return self._evaluator.calculate_leftover_points(hand)

    def evaluate_victory(self, state: dict[str, Any]) -> GameResult:
        winner_id = state.get("round_winner_id")
        if winner_id:
            return GameResult(
                finished=True,
                winner_id=winner_id,
                reason="Victoria en ronda única bajo modalidad Clásica (4-3-3).",
            )
        return GameResult(finished=False)
