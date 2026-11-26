from typing import Any
from src.core.rules.contracts import Card, IGameModePlugin
from .betting_pot import BettingPot


class RoundScoring:
    def __init__(self, betting_pot: BettingPot) -> None:
        self._betting_pot = betting_pot

    def settle_classic_round(
        self, state: dict[str, Any], winner_id: str
    ) -> dict[str, Any]:
        settlement = self._betting_pot.award_pot(state["pot"], winner_id)
        state["status"] = "FINISHED"
        state["winner_id"] = winner_id
        state["settlement"] = settlement
        return state

    def apply_apuntado_penalties(
        self,
        state: dict[str, Any],
        winner_id: str,
        plugin: IGameModePlugin,
    ) -> dict[str, Any]:
        scores: dict[str, int] = state.setdefault("accumulated_scores", {})
        round_penalties: dict[str, int] = {}
        for pid, raw_hand in state["hands"].items():
            if pid == winner_id:
                round_penalties[pid] = 0
                scores.setdefault(pid, 0)
            else:
                cards = [Card.from_id(cid) for cid in raw_hand]
                penalty = plugin.calculate_penalty(cards)
                round_penalties[pid] = penalty
                scores[pid] = scores.get(pid, 0) + penalty

        state["last_round_penalties"] = round_penalties
        victory = plugin.evaluate_victory(state)
        if victory.finished and victory.winner_id:
            state["status"] = "FINISHED"
            state["winner_id"] = victory.winner_id
            state["settlement"] = self._betting_pot.award_pot(
                state["pot"], victory.winner_id
            )
        return state
