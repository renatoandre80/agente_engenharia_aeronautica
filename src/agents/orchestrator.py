"""
Orchestrator agent — the public-facing entry point of the multi-agent system.

Uses AgentTool to wrap each domain agent as a callable tool. This gives the
orchestrator full flexibility to:
  - Route simple questions to a single specialist
  - Consult multiple specialists in sequence for cross-domain questions
  - Synthesise answers into a single coherent response

The orchestrator itself does NOT query ChromaDB directly; it relies entirely
on the specialist agents for domain knowledge.
"""
from google.adk.agents import LlmAgent
from google.adk.tools.agent_tool import AgentTool

from src.config import GEMINI_MODEL
from src.agents.domain_agents import create_all_domain_agents
from src.agents.prompts import ORCHESTRATOR_PROMPT


def create_orchestrator() -> LlmAgent:
    """Build and return the orchestrator with all domain agents as tools."""
    domain_agents = create_all_domain_agents()

    agent_tools = [AgentTool(agent=agent) for agent in domain_agents.values()]

    return LlmAgent(
        name="orquestrador_aeronautico",
        model=GEMINI_MODEL,
        description=(
            "Orquestrador do sistema multiagente de suporte a engenheiros "
            "aeronáuticos, baseado nos documentos técnicos da ANAC."
        ),
        instruction=ORCHESTRATOR_PROMPT,
        tools=agent_tools,
    )
