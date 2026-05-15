"""
ADK entry point.

`adk run .`  — CLI interactive session
`adk web .`  — web UI (localhost:8000)

Before running for the first time:
    python scripts/ingest.py --no-images   # fast (~2 min, no image captions)
    python scripts/ingest.py               # full (~100 min, includes image captions)
"""
from src.agents.orchestrator import create_orchestrator

root_agent = create_orchestrator()
