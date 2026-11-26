from typing import Any
from src.core.persistence.repository import IGameStateRepository


class RealtimeSync:
    def __init__(self, repository: IGameStateRepository) -> None:
        self._repository = repository

    def get_updated_state(
        self, session_id: str, viewer_id: str | None = None
    ) -> dict[str, Any]:
        state = self._repository.find_by_id(session_id)
        if state is None:
            raise KeyError("Partida no encontrada.")

        sanitized_hands = {}
        for pid, cards in state.get("hands", {}).items():
            if viewer_id is None or pid == viewer_id:
                sanitized_hands[pid] = cards
            else:
                sanitized_hands[pid] = [f"HIDDEN_{i}" for i in range(len(cards))]

        return {
            "id": state["id"],
            "mode": state["mode"],
            "bet": state["bet"],
            "pot": state["pot"],
            "status": state["status"],
            "version": state["version"],
            "round_number": state["round_number"],
            "players": state["players"],
            "player_order": state["player_order"],
            "hands": sanitized_hands,
            "deck_count": len(state.get("deck", [])),
            "top_discard": state["discard_pile"][-1] if state.get("discard_pile") else None,
            "current_turn": state.get("current_turn"),
            "turn_phase": state.get("turn_phase"),
            "accumulated_scores": state.get("accumulated_scores", {}),
            "winner_id": state.get("winner_id"),
            "last_close_validation": state.get("last_close_validation"),
            "last_round_penalties": state.get("last_round_penalties"),
        }
