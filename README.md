# Agentic Recovery and Incident Response

A deliberately small proof of concept for the paper **“Agentic Self-Healing for Data & AI Pipelines: An Affordable Vendor-Agnostic Architecture using Open-Source Software.”**

The paper proposes a guarded recovery loop:

> detect → triage → diagnose → plan → approve → remediate → verify → learn

This repository expresses that idea in one reviewable Python file. It is not a production framework and it does not connect to production infrastructure.

## What the example demonstrates

- **Typed incident and diagnosis contracts** using Pydantic.
- **Deterministic before generative:** known signatures bypass the model.
- **Agentic diagnosis:** ambiguous evidence is passed to a Pydantic AI agent.
- **Allowlisted remediation:** the agent can only propose `retry_task` or `escalate`.
- **Risk-based approval:** deterministic policy—not the agent—classifies risk, and only a low-risk retry is auto-approved.
- **Guarded execution:** remediation is represented by a narrow function, not arbitrary shell access.
- **Verification and learning:** the result is checked and recorded as a typed incident episode in local process memory.

The default run uses Pydantic AI’s offline `TestModel`, so it is deterministic, free, and requires no API key. This keeps the proof of concept easy to review while preserving the same structured agent boundary that a real model would use.

## Run with UV

```bash
uv sync
uv run python main.py
```

Expected lifecycle:

```text
DETECT     incident received
DIAGNOSE   ambiguous incident sent to the Pydantic AI agent
APPROVE    auto-approved
REMEDIATE  simulated orchestrator.retry_task()
VERIFY     recovered
LEARN      episode recorded
```

## Test with OpenRouter

OpenRouter support is installed by default. Create a `.env` file:

```dotenv
OPENROUTER_API_KEY=your-key
MODEL=openrouter:deepseek/deepseek-v4-flash
```

Then run:

```bash
uv run python main.py
```

You can replace the model identifier with any OpenRouter model that supports structured output. The `openrouter:` prefix tells Pydantic AI to use OpenRouter, while `OPENROUTER_API_KEY` supplies the credential. `.env` is excluded from Git.

To return to the free offline demo, remove or comment out `MODEL`; the API key may remain in `.env`.

The architecture remains vendor-agnostic: changing the model does not change the incident, policy, approval, execution, or verification contracts.

## Safety boundary

This code simulates remediation. A production implementation should put execution behind authenticated APIs or durable workflows, enforce rate and blast-radius limits, require human approval for consequential actions, redact sensitive evidence, keep an immutable audit trail, and escalate whenever evidence is insufficient.

For a deeper implementation with configuration, incident memory, provider interfaces, CLI commands, and cookbook examples, see **Lumis SDK**.
