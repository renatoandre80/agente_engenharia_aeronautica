"""
ADK entry point for `adk web .` (run from the project root).

adk web expects:  <agents_dir>/<agent_name>/agent.py
Our layout:       agente_aeronautico/aeronautico/agent.py

sys.path is adjusted so that `src.*` imports resolve correctly
from the project root (agente_aeronautico/).
"""
import sys
from pathlib import Path

# Add project root to path so src.* imports work when ADK loads this file
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.agents.orchestrator import create_orchestrator

root_agent = create_orchestrator()
