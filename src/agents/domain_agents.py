"""
Factory for the 8 domain-specific LlmAgents.

Each agent receives:
  - A specialized system prompt (from prompts.py)
  - A single RAG tool that queries its exclusive ChromaDB collection
"""
from google.adk.agents import LlmAgent

from src.config import GEMINI_MODEL, DOMAIN_CONFIG
from src.tools.rag_tool import create_rag_tool
from src.agents.prompts import (
    INTRODUCAO_AVIACAO_PROMPT,
    CONSTRUCAO_AERONAVES_PROMPT,
    PRINCIPIOS_VOO_PROMPT,
    AERODINAMICA_VOO_PROMPT,
    CONTROLES_VOO_PROMPT,
    SISTEMAS_AERONAVES_PROMPT,
    INSTRUMENTOS_VOO_PROMPT,
    MANUAIS_VOO_PROMPT,
)

_PROMPTS: dict[str, str] = {
    "introducao_aviacao":   INTRODUCAO_AVIACAO_PROMPT,
    "construcao_aeronaves": CONSTRUCAO_AERONAVES_PROMPT,
    "principios_voo":       PRINCIPIOS_VOO_PROMPT,
    "aerodinamica_voo":     AERODINAMICA_VOO_PROMPT,
    "controles_voo":        CONTROLES_VOO_PROMPT,
    "sistemas_aeronaves":   SISTEMAS_AERONAVES_PROMPT,
    "instrumentos_voo":     INSTRUMENTOS_VOO_PROMPT,
    "manuais_voo":          MANUAIS_VOO_PROMPT,
}


def create_domain_agent(collection_name: str) -> LlmAgent:
    """Create a single domain LlmAgent with its exclusive RAG tool."""
    info = DOMAIN_CONFIG[collection_name]
    rag_fn = create_rag_tool(collection_name, info["name"])

    return LlmAgent(
        name=f"agente_{collection_name}",
        model=GEMINI_MODEL,
        description=info["description"],
        instruction=_PROMPTS[collection_name],
        tools=[rag_fn],
    )


def create_all_domain_agents() -> dict[str, LlmAgent]:
    """Create all 8 domain agents. Returns a dict keyed by collection name."""
    return {name: create_domain_agent(name) for name in DOMAIN_CONFIG}
