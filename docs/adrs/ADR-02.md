# ADR-02: Adoptar Microkernel / Plug-in para las modalidades de juego
**Estado:** Aceptado  
**Decisión:** Aislar la variabilidad de reglas detrás del contrato `IGameModePlugin` y el registro `GameModeRegistry`, evitando condicionales por modalidad en el núcleo orquestador.
