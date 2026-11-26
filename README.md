# BarajaArch MVP — Sistema Digital de Juego de Cartas

Proyecto de **Fundamentos de Arquitectura de Software** (Universidad Nacional de Colombia).  
Implementación del Producto Mínimo Viable (MVP) para las variantes **Clásica (4-3-3)** y **Apuntado a 101 puntos**, basado en el marco teórico de *Fundamentals of Software Architecture* (2.ª ed., 2025) de Mark Richards y Neal Ford.

## Integrantes del Equipo
- **Manuel Mera Mera** (`mmeram@unal.edu.co`)
- **Santiago Herrera** (`sherreraal@unal.edu.co`)
- **Simón López** (`silopezr@unal.edu.co`)
- **Mauricio Vélez** (`mevelezs@unal.edu.co`)

## Arquitectura Implementada
- **Estilo Arquitectónico:** Monolito Modular particionado por dominio (`core.orchestration`, `core.rules`, `core.persistence`) + patrón **Microkernel / Plug-in** (`GameModeRegistry` + `IGameModePlugin`) para aislar las reglas de juego.
- **Stack Tecnológico:** Python 3.12, FastAPI (REST/JSON), SQLite + SQLAlchemy (persistencia transaccional ACID), HTML5/CSS3/JS (cliente ligero con *polling*).
- **Gobernanza Arquitectónica:** Suite automatizada de *Fitness Functions* en `tests/architecture/test_fitness_functions.py` y control de complejidad ciclomática con `Radon` en GitHub Actions.

## Ejecución Rápida Local
```bash
python -m venv .venv
source .venv/bin/activate  # En Windows: .venv\Scripts\activate
pip install -r requirements.txt
pytest -v
uvicorn src.bootstrap:app --host 0.0.0.0 --port 8080
```
Abrir `http://localhost:8080` en el navegador web.
