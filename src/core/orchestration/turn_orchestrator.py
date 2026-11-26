from typing import Any
from src.core.persistence.repository import IGameStateRepository
from src.core.rules.contracts import GameMode
from src.core.rules.registry import GameModeRegistry
from .deck_management import DeckManagement
from .round_scoring import RoundScoring


class ConflictVersionError(Exception):
    pass


class RuleValidationError(Exception):
    pass


class TurnOrchestrator:
    def __init__(
        self,
        registry: GameModeRegistry,
        repository: IGameStateRepository,
        scoring: RoundScoring,
        deck: DeckManagement,
    ) -> None:
        self._registry = registry
        self._repository = repository
        self._scoring = scoring
        self._deck = deck

    def _validate_turn_and_version(
        self, state: dict[str, Any] | None, player_id: str, observed_version: int
    ) -> dict[str, Any]:
        if state is None:
            raise KeyError("Partida no encontrada.")
        if state["status"] != "IN_PROGRESS":
            raise ValueError("La partida no está en curso.")
        if state["version"] != observed_version:
            raise ConflictVersionError(
                f"Conflicto de versión: esperada {state['version']}, recibida {observed_version}."
            )
        if state["current_turn"] != player_id:
            raise PermissionError("No es el turno de este jugador.")
        return state

    def draw_card(
        self, session_id: str, player_id: str, observed_version: int, from_discard: bool = False
    ) -> dict[str, Any]:
        state = self._validate_turn_and_version(
            self._repository.find_by_id(session_id), player_id, observed_version
        )
        if state["turn_phase"] != "DRAW":
            raise ValueError("Debes descartar una carta antes de volver a robar.")

        if from_discard:
            if not state["discard_pile"]:
                raise ValueError("El pozo de descarte está vacío.")
            card = state["discard_pile"].pop()
        else:
            if not state["deck"]:
                if len(state["discard_pile"]) <= 1:
                    raise ValueError("No quedan cartas disponibles en el mazo.")
                top_discard = state["discard_pile"].pop()
                state["deck"] = self._deck.build_and_shuffle()
                state["discard_pile"] = [top_discard]
            card = state["deck"].pop()

        state["hands"][player_id].append(card)
        state["turn_phase"] = "DISCARD"
        state["version"] += 1
        state["last_action"] = {
            "player_id": player_id,
            "type": "DRAW",
            "detail": "POZO" if from_discard else "MAZO",
        }
        return self._repository.save(state)

    def discard_card(
        self, session_id: str, player_id: str, card_id: str, observed_version: int
    ) -> dict[str, Any]:
        state = self._validate_turn_and_version(
            self._repository.find_by_id(session_id), player_id, observed_version
        )
        if state["turn_phase"] != "DISCARD":
            raise ValueError("Debes robar una carta antes de descartar.")
        hand = state["hands"][player_id]
        if card_id not in hand:
            raise ValueError("La carta seleccionada no pertenece a tu mano.")

        hand.remove(card_id)
        state["discard_pile"].append(card_id)

        order = state["player_order"]
        next_idx = (order.index(player_id) + 1) % len(order)
        state["current_turn"] = order[next_idx]
        state["turn_phase"] = "DRAW"
        state["version"] += 1
        state["last_action"] = {
            "player_id": player_id,
            "type": "DISCARD",
            "detail": card_id,
        }
        return self._repository.save(state)

    def attempt_close_round(
        self, session_id: str, player_id: str, observed_version: int
    ) -> dict[str, Any]:
        state = self._validate_turn_and_version(
            self._repository.find_by_id(session_id), player_id, observed_version
        )
        if state["turn_phase"] != "DISCARD":
            raise ValueError("Solo puedes declarar cierre después de robar carta.")

        mode = GameMode(state["mode"])
        plugin = self._registry.get_plugin(mode)
        read_only_view = {
            "hand": list(state["hands"][player_id]),
            "round_number": state["round_number"],
            "accumulated_scores": dict(state["accumulated_scores"]),
        }
        result = plugin.validate_close(read_only_view)
        if not result.valid:
            raise RuleValidationError(result.message)

        state["last_close_validation"] = {
            "winner_id": player_id,
            "combinations": result.combinations,
            "leftover_points": result.leftover_points,
            "message": result.message,
        }

        if mode == GameMode.CLASICA:
            state = self._scoring.settle_classic_round(state, player_id)
        else:
            state = self._scoring.apply_apuntado_penalties(state, player_id, plugin)
            if state["status"] != "FINISHED":
                state["round_number"] += 1
                deck = self._deck.build_and_shuffle()
                hands, remaining = self._deck.deal_cards(state["player_order"], deck)
                state["hands"] = hands
                state["deck"] = remaining
                state["discard_pile"] = []
                state["current_turn"] = state["player_order"][0]
                state["turn_phase"] = "DISCARD"

        state["version"] += 1
        state["last_action"] = {
            "player_id": player_id,
            "type": "CLOSE_ROUND",
            "detail": result.message,
        }
        return self._repository.save(state)
