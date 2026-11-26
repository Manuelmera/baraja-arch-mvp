from typing import Any
import uuid
from src.core.persistence.repository import IGameStateRepository
from src.core.rules.contracts import GameMode
from .betting_pot import BettingPot
from .deck_management import DeckManagement


class RoomSession:
    def __init__(
        self,
        repository: IGameStateRepository,
        deck: DeckManagement,
        betting_pot: BettingPot,
    ) -> None:
        self._repository = repository
        self._deck = deck
        self._betting_pot = betting_pot

    def create_room(self, mode: GameMode, bet: float, host_id: str, host_name: str) -> dict[str, Any]:
        session_id = str(uuid.uuid4())[:8]
        state: dict[str, Any] = {
            "id": session_id,
            "mode": mode.value,
            "bet": bet,
            "pot": 0.0,
            "status": "WAITING",
            "version": 1,
            "round_number": 1,
            "players": {host_id: host_name},
            "player_order": [host_id],
            "hands": {},
            "deck": [],
            "discard_pile": [],
            "current_turn": None,
            "turn_phase": "DISCARD",
            "accumulated_scores": {host_id: 0},
            "winner_id": None,
        }
        return self._repository.save(state)

    def join_room(self, session_id: str, player_id: str, player_name: str) -> dict[str, Any]:
        state = self._repository.find_by_id(session_id)
        if state is None:
            raise KeyError("Sala no encontrada.")
        if state["status"] != "WAITING":
            raise ValueError("La partida ya inició; no se admiten nuevos jugadores.")
        if player_id not in state["players"]:
            state["players"][player_id] = player_name
            state["player_order"].append(player_id)
            state["accumulated_scores"][player_id] = 0
            state["version"] += 1
        return self._repository.save(state)

    def start_game(self, session_id: str) -> dict[str, Any]:
        state = self._repository.find_by_id(session_id)
        if state is None:
            raise KeyError("Sala no encontrada.")
        if len(state["player_order"]) < 2:
            raise ValueError("Se requieren al menos 2 jugadores para iniciar.")
        deck = self._deck.build_and_shuffle()
        hands, remaining_deck = self._deck.deal_cards(state["player_order"], deck)
        state["status"] = "IN_PROGRESS"
        state["pot"] = self._betting_pot.calculate_pot(
            state["bet"], len(state["player_order"])
        )
        state["hands"] = hands
        state["deck"] = remaining_deck
        state["discard_pile"] = []
        state["current_turn"] = state["player_order"][0]
        state["turn_phase"] = "DISCARD"
        state["version"] += 1
        return self._repository.save(state)
