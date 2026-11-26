from abc import ABC, abstractmethod
from contextlib import contextmanager
import json
from typing import Any, Callable
from sqlalchemy import (
    Column,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    create_engine,
    event,
)
from sqlalchemy.orm import declarative_base, sessionmaker

Base = declarative_base()


class JugadorModel(Base):
    __tablename__ = "Jugador"
    id = Column(String, primary_key=True)
    nombre = Column(String, nullable=False)


class PartidaModel(Base):
    __tablename__ = "Partida"
    id = Column(String, primary_key=True)
    modalidad = Column(String, nullable=False)
    apuesta = Column(Float, nullable=False, default=0.0)
    pozo_total = Column(Float, nullable=False, default=0.0)
    estado = Column(String, nullable=False, default="WAITING")
    version = Column(Integer, nullable=False, default=1)
    ronda_actual = Column(Integer, nullable=False, default=1)
    turno_jugador_id = Column(String, nullable=True)
    fase_turno = Column(String, nullable=False, default="DRAW")
    ganador_id = Column(String, nullable=True)
    state_json = Column(Text, nullable=False, default="{}")


class RondaModel(Base):
    __tablename__ = "Ronda"
    id = Column(Integer, primary_key=True, autoincrement=True)
    partida_id = Column(String, ForeignKey("Partida.id"), nullable=False)
    numero_ronda = Column(Integer, nullable=False)
    ganador_ronda_id = Column(String, nullable=True)
    estado = Column(String, nullable=False, default="EN_CURSO")


class ManoJugadorModel(Base):
    __tablename__ = "Mano_Jugador"
    id = Column(Integer, primary_key=True, autoincrement=True)
    partida_id = Column(String, ForeignKey("Partida.id"), nullable=False)
    jugador_id = Column(String, ForeignKey("Jugador.id"), nullable=False)
    cartas_json = Column(Text, nullable=False, default="[]")


class TurnoJugadaModel(Base):
    __tablename__ = "Turno_Jugada"
    id = Column(Integer, primary_key=True, autoincrement=True)
    partida_id = Column(String, ForeignKey("Partida.id"), nullable=False)
    jugador_id = Column(String, ForeignKey("Jugador.id"), nullable=False)
    accion = Column(String, nullable=False)
    detalle = Column(String, nullable=True)


class PuntajeAcumuladoModel(Base):
    __tablename__ = "Puntaje_Acumulado"
    id = Column(Integer, primary_key=True, autoincrement=True)
    partida_id = Column(String, ForeignKey("Partida.id"), nullable=False)
    jugador_id = Column(String, ForeignKey("Jugador.id"), nullable=False)
    puntaje = Column(Integer, nullable=False, default=0)


class IGameStateRepository(ABC):
    @abstractmethod
    def save(self, state: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def find_by_id(self, session_id: str) -> dict[str, Any] | None:
        raise NotImplementedError

    @abstractmethod
    def execute_transaction(self, operation: Callable[[Any], Any]) -> Any:
        raise NotImplementedError


class SQLiteGameStateRepository(IGameStateRepository):
    def __init__(self, db_url: str = "sqlite:///./baraja_arch.db") -> None:
        self._engine = create_engine(
            db_url, connect_args={"check_same_thread": False}
        )

        @event.listens_for(self._engine, "connect")
        def _set_sqlite_pragma(dbapi_connection, connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

        Base.metadata.create_all(self._engine)
        self._session_factory = sessionmaker(bind=self._engine)

    @contextmanager
    def _session_scope(self):
        session = self._session_factory()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def save(self, state: dict[str, Any]) -> dict[str, Any]:
        with self._session_scope() as session:
            partida = session.get(PartidaModel, state["id"])
            if partida is None:
                partida = PartidaModel(
                    id=state["id"],
                    modalidad=state["mode"],
                    apuesta=state["bet"],
                    pozo_total=state["pot"],
                    estado=state["status"],
                    version=state["version"],
                    ronda_actual=state["round_number"],
                    turno_jugador_id=state.get("current_turn"),
                    fase_turno=state.get("turn_phase", "DRAW"),
                    ganador_id=state.get("winner_id"),
                    state_json=json.dumps(state),
                )
                session.add(partida)
            else:
                partida.pozo_total = state["pot"]
                partida.estado = state["status"]
                partida.version = state["version"]
                partida.ronda_actual = state["round_number"]
                partida.turno_jugador_id = state.get("current_turn")
                partida.fase_turno = state.get("turn_phase", "DRAW")
                partida.ganador_id = state.get("winner_id")
                partida.state_json = json.dumps(state)

            for pid, pname in state.get("players", {}).items():
                if session.get(JugadorModel, pid) is None:
                    session.add(JugadorModel(id=pid, nombre=pname))

            for pid, pts in state.get("accumulated_scores", {}).items():
                row = (
                    session.query(PuntajeAcumuladoModel)
                    .filter_by(partida_id=state["id"], jugador_id=pid)
                    .first()
                )
                if row is None:
                    session.add(
                        PuntajeAcumuladoModel(
                            partida_id=state["id"], jugador_id=pid, puntaje=pts
                        )
                    )
                else:
                    row.puntaje = pts

            if state.get("last_action"):
                act = state["last_action"]
                session.add(
                    TurnoJugadaModel(
                        partida_id=state["id"],
                        jugador_id=act["player_id"],
                        accion=act["type"],
                        detalle=act.get("detail", ""),
                    )
                )
        return state

    def find_by_id(self, session_id: str) -> dict[str, Any] | None:
        with self._session_scope() as session:
            partida = session.get(PartidaModel, session_id)
            if partida is None:
                return None
            return json.loads(partida.state_json)

    def execute_transaction(self, operation: Callable[[Any], Any]) -> Any:
        with self._session_scope() as session:
            return operation(session)
