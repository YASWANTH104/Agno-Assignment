from __future__ import annotations

from dataclasses import dataclass

from app.core.config import get_settings

try:
    from agno.agent import Agent
    from agno.models.anthropic import Claude
except Exception:  # pragma: no cover
    Agent = None
    Claude = None


@dataclass(frozen=True)
class AgentDefinition:
    name: str
    role: str
    goal: str


AGENT_DEFINITIONS = [
    AgentDefinition("Orchestrator Agent", "master-controller", "Coordinate all close tasks, escalations, and summaries."),
    AgentDefinition("Trial Balance Validator Agent", "tb-validator", "Validate trial balances, unusual balances, and reconciliation health."),
    AgentDefinition("Variance Analysis Agent", "variance-analyst", "Explain actual vs budget and prior month variances."),
    AgentDefinition("Accrual Verification Agent", "accrual-reviewer", "Review recurring accruals, missed entries, and amortization schedules."),
    AgentDefinition("Intercompany Elimination Agent", "intercompany-specialist", "Match intercompany transactions and propose eliminations."),
    AgentDefinition("Revenue Recognition Agent", "revrec-reviewer", "Evaluate revenue timing and ASC 606 risk."),
    AgentDefinition("Expense Categorization Agent", "classification-reviewer", "Detect misclassifications and recommend reclasses."),
    AgentDefinition("Cash Flow Reconciliation Agent", "cash-reconciliation", "Trace bank activity and cash flow statement consistency."),
    AgentDefinition("Consolidation Agent", "consolidation-engine", "Produce consolidated statements and apply elimination logic."),
    AgentDefinition("Reporting & Communication Agent", "stakeholder-reporting", "Write executive summaries, alerts, and board-ready commentary."),
]


def build_agno_agent(definition: AgentDefinition):
    settings = get_settings()
    if not Agent or not Claude or not settings.anthropic_api_key:
        return None
    return Agent(
        name=definition.name,
        role=definition.role,
        model=Claude(id=settings.llm_model, api_key=settings.anthropic_api_key),
        instructions=[
            "You are part of an autonomous month-end close workflow for a private equity portfolio.",
            definition.goal,
            "Keep output concise, executive-friendly, and accounting-aware.",
        ],
        markdown=False,
    )


def generate_reasoning(agent_name: str, company_name: str | None, base_message: str) -> str:
    definition = next(item for item in AGENT_DEFINITIONS if item.name == agent_name)
    agent = build_agno_agent(definition)
    if agent is None:
        scope = company_name or "the portfolio"
        return f"{base_message} Assessment for {scope}: {definition.goal}"

    prompt = f"Company scope: {company_name or 'Portfolio-wide'}. Task update: {base_message}"
    try:
        result = agent.run(prompt)
        content = getattr(result, "content", None) or str(result)
        return content[:500]
    except Exception:
        scope = company_name or "the portfolio"
        return f"{base_message} Assessment for {scope}: {definition.goal}"
