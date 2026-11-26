import pathlib
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from src.core.orchestration.room_session import RoomSession
from src.core.orchestration.turn_orchestrator import (
    ConflictVersionError,
    RuleValidationError,
    TurnOrchestrator,
)
from src.core.rules.contracts import Card, GameMode
from src.core.rules.hand_evaluator import HandEvaluator
from src.sync.realtime_sync import RealtimeSync


def build_fastapi_app(
    room_service: RoomSession,
    orchestrator: TurnOrchestrator,
    sync_service: RealtimeSync,
    hand_evaluator: HandEvaluator,
) -> FastAPI:
    app = FastAPI(title="BarajaArch MVP API", version="1.0.0")

    class CreateGameReq(BaseModel):
        mode: GameMode
        bet: float = 1000.0
        host_id: str
        host_name: str

    class JoinGameReq(BaseModel):
        player_id: str
        player_name: str

    class DrawReq(BaseModel):
        player_id: str
        observed_version: int
        from_discard: bool = False

    class DiscardReq(BaseModel):
        player_id: str
        card_id: str
        observed_version: int

    class CloseReq(BaseModel):
        player_id: str
        observed_version: int

    class PreviewReq(BaseModel):
        hand: list[str]

    @app.get("/", response_class=HTMLResponse)
    def serve_ui():
        html_path = pathlib.Path(__file__).parent / "static" / "index.html"
        return html_path.read_text(encoding="utf-8")

    @app.post("/games")
    def create_game(req: CreateGameReq):
        return room_service.create_room(req.mode, req.bet, req.host_id, req.host_name)

    @app.post("/games/{session_id}/join")
    def join_game(session_id: str, req: JoinGameReq):
        try:
            return room_service.join_room(session_id, req.player_id, req.player_name)
        except KeyError as e:
            raise HTTPException(status_code=404, detail=str(e))
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))

    @app.post("/games/{session_id}/start")
    def start_game(session_id: str):
        try:
            return room_service.start_game(session_id)
        except KeyError as e:
            raise HTTPException(status_code=404, detail=str(e))
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))

    @app.post("/games/{session_id}/draw")
    def draw_card(session_id: str, req: DrawReq):
        try:
            return orchestrator.draw_card(
                session_id, req.player_id, req.observed_version, req.from_discard
            )
        except KeyError as e:
            raise HTTPException(status_code=404, detail=str(e))
        except ConflictVersionError as e:
            raise HTTPException(status_code=409, detail=str(e))
        except (ValueError, PermissionError) as e:
            raise HTTPException(status_code=400, detail=str(e))

    @app.post("/games/{session_id}/discard")
    def discard_card(session_id: str, req: DiscardReq):
        try:
            return orchestrator.discard_card(
                session_id, req.player_id, req.card_id, req.observed_version
            )
        except KeyError as e:
            raise HTTPException(status_code=404, detail=str(e))
        except ConflictVersionError as e:
            raise HTTPException(status_code=409, detail=str(e))
        except (ValueError, PermissionError) as e:
            raise HTTPException(status_code=400, detail=str(e))

    @app.post("/games/{session_id}/close")
    def close_round(session_id: str, req: CloseReq):
        try:
            return orchestrator.attempt_close_round(
                session_id, req.player_id, req.observed_version
            )
        except KeyError as e:
            raise HTTPException(status_code=404, detail=str(e))
        except ConflictVersionError as e:
            raise HTTPException(status_code=409, detail=str(e))
        except RuleValidationError as e:
            raise HTTPException(status_code=422, detail=str(e))
        except (ValueError, PermissionError) as e:
            raise HTTPException(status_code=400, detail=str(e))

    @app.get("/games/{session_id}/state")
    def get_state(session_id: str, viewer_id: str | None = None):
        try:
            return sync_service.get_updated_state(session_id, viewer_id=viewer_id)
        except KeyError as e:
            raise HTTPException(status_code=404, detail=str(e))

    @app.post("/preview-hand")
    def preview_hand(req: PreviewReq):
        cards = [Card.from_id(c) for c in req.hand]
        return {
            "leftover_points": hand_evaluator.calculate_leftover_points(cards),
            "detected_sets_count": len(hand_evaluator.detect_sets(cards)),
        }

    return app
