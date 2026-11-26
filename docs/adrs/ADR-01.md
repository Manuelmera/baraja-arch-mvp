# ADR-01: Adoptar particionamiento por dominio
**Estado:** Aceptado  
**Decisión:** Se adopta un monolito modular particionado por dominio (`Sala`, `Mazo`, `Turnos`, `Reglas`, `Puntaje y apuestas`). La interfaz de usuario, la comunicación API y la persistencia son componentes transversales desacoplados mediante contratos.
