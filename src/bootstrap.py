from fastapi import FastAPI
from src.core.orchestration.betting_pot import BettingPot
from src.core.orchestration.deck_management import DeckManagement
from src.core.orchestration.room_session import RoomSession
from src.core.orchestration.round_scoring import RoundScoring
from src.core.orchestration.turn_orchestrator import TurnOrchestrator
from src.core.persistence.repository import SQLiteGameStateRepository
from src.core.rules.hand_evaluator import HandEvaluator
from src.core.rules.registry import GameModeRegistry
from src.plugins.rules.apuntado.plugin import ReglaApuntadoPlugin
from src.plugins.rules.clasica.plugin import ReglaClasicaPlugin
from src.presentation.main import build_fastapi_app
from src.sync.realtime_sync import RealtimeSync


def create_app(db_url: str = "sqlite:///./baraja_arch.db") -> FastAPI:
    repository = SQLiteGameStateRepository(db_url=db_url)
    registry = GameModeRegistry()
    registry.register(ReglaClasicaPlugin())
    registry.register(ReglaApuntadoPlugin())

    deck = DeckManagement()
    betting = BettingPot()
    scoring = RoundScoring(betting_pot=betting)
    room_service = RoomSession(repository=repository, deck=deck, betting_pot=betting)
    orchestrator = TurnOrchestrator(
        registry=registry, repository=repository, scoring=scoring, deck=deck
    )
    sync_service = RealtimeSync(repository=repository)
    hand_evaluator = HandEvaluator()

    return build_fastapi_app(
        room_service=room_service,
        orchestrator=orchestrator,
        sync_service=sync_service,
        hand_evaluator=hand_evaluator,
    )


app = create_app()
