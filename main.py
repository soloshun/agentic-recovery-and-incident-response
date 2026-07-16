"""Minimal proof of concept for Agentic Recovery and Incident Response."""

import json
import os
from typing import Literal

from pydantic import BaseModel, Field
from pydantic_ai import Agent
from pydantic_ai.models.test import TestModel
from dotenv import load_dotenv

load_dotenv()


class Incident(BaseModel):
    pipeline: str
    signal: str
    evidence: list[str]


class Diagnosis(BaseModel):
    failure_class: Literal["data", "schema", "infrastructure", "orchestration", "model", "unknown"]
    root_cause: str
    cited_evidence: list[str]
    confidence: float = Field(ge=0, le=1)
    action: Literal["retry_task", "escalate"]


class Episode(BaseModel):
    incident: Incident
    diagnosis: Diagnosis
    risk: Literal["low", "high"]
    approved: bool
    executed: bool
    verified: bool


DEMO_DIAGNOSIS = Diagnosis(
    failure_class="orchestration",
    root_cause="The sensor lost its worker during spot-instance preemption and remained stuck.",
    cited_evidence=[
        "worker termination occurred during the sensor poll",
        "task duration exceeded its normal threshold",
    ],
    confidence=0.93,
    action="retry_task",
)

ACTION_RISK: dict[str, Literal["low", "high"]] = {
    "retry_task": "low",
    "escalate": "high",
}
MEMORY: list[Episode] = []


def build_agent() -> Agent[None, Diagnosis]:
    """Use an offline model by default; set MODEL to use OpenRouter."""
    model_name = os.getenv("MODEL")
    model = model_name or TestModel(custom_output_args=DEMO_DIAGNOSIS.model_dump())
    return Agent(
        model,
        output_type=Diagnosis,
        instructions=(
            "Diagnose pipeline incidents from supplied evidence. Cite only supplied evidence. "
            "Choose only retry_task or escalate. Use escalate for uncertainty or high risk."
        ),
    )


def deterministic_match(incident: Incident) -> Diagnosis | None:
    """Known signatures bypass the LLM, as proposed by the paper."""
    text = " ".join(incident.evidence).lower()
    if "worker preempted" in text and "sensor stuck" in text:
        return DEMO_DIAGNOSIS.model_copy(update={"cited_evidence": incident.evidence})
    return None


def evaluate_policy(diagnosis: Diagnosis) -> tuple[Literal["low", "high"], bool]:
    """Risk belongs to deterministic policy, never to the model."""
    risk = ACTION_RISK[diagnosis.action]
    return risk, diagnosis.action == "retry_task" and risk == "low"


def execute_guarded(diagnosis: Diagnosis, approved: bool) -> bool:
    """A tiny stand-in for a controlled orchestrator API, not shell access."""
    if not approved or diagnosis.action != "retry_task":
        return False
    print("REMEDIATE  simulated orchestrator.retry_task()")
    return True


def verify(executed: bool) -> bool:
    """A real implementation would re-run the failed check and watch metrics."""
    return executed


def run(incident: Incident) -> Episode:
    print("DETECT     incident received")
    diagnosis = deterministic_match(incident)
    if diagnosis:
        print("DIAGNOSE   known signature matched; no model call")
    else:
        print("DIAGNOSE   ambiguous incident sent to the Pydantic AI agent")
        prompt = incident.model_dump_json(indent=2)
        diagnosis = build_agent().run_sync(prompt).output

    risk, approved = evaluate_policy(diagnosis)
    print(f"APPROVE    {'auto-approved' if approved else 'human review required'}")
    executed = execute_guarded(diagnosis, approved)
    verified = verify(executed)
    print(f"VERIFY     {'recovered' if verified else 'escalated'}")

    episode = Episode(
        incident=incident,
        diagnosis=diagnosis,
        risk=risk,
        approved=approved,
        executed=executed,
        verified=verified,
    )
    MEMORY.append(episode)
    print("LEARN      episode recorded\n")
    print(json.dumps(episode.model_dump(), indent=2))
    return episode


if __name__ == "__main__":
    run(
        Incident(
            pipeline="daily-customer-ingestion",
            signal="sensor duration exceeded 20 minutes",
            evidence=[
                "worker termination occurred during the sensor poll",
                "task duration exceeded its normal threshold",
            ],
        )
    )
