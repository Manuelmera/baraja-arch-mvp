# ADR-04: Modelo relacional SQL con SQLite para el MVP
**Estado:** Aceptado  
**Decisión:** Persistir `Jugador`, `Partida`, `Ronda`, `Mano_Jugador`, `Turno_Jugada` y `Puntaje_Acumulado` en SQLite con SQLAlchemy, llaves foráneas activas y transacciones ACID.
