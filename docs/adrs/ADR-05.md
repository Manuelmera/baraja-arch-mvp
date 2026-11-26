# ADR-05: Estrategia de sincronización por polling y control optimista de versión
**Estado:** Aceptado  
**Decisión:** Sincronizar clientes mediante consulta periódica (`GET /games/{id}/state`) atendida por `RealtimeSync` y validar comandos de mutación con `observedVersion` para evitar condiciones de carrera (`HTTP 409`).
