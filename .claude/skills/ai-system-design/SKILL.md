---
name: ai-system-design
description: Use when adding or changing an LLM call, a prompt, a model or provider, a tool given to the tutor, an agent graph, a Deep Agent role or a fallback in Learniverse.
---

# AI system design

The model proposes content under constraints. The server decides transitions, rights, budget and provider.

## Inputs

The ticket, [docs/ai/INDEX.md](../../../docs/ai/INDEX.md), blueprint cards `s13` (gateway, prompts), `s14`
(orchestration) and `s21b` (Deep Agent) when they apply. For LangGraph or Deep Agents code, read the installed
`deep-agents-*` or `langgraph-*` skill, then check the pinned version's documentation.

## Steps

1. Ask whether a deterministic function or a stored result answers the need. If yes, stop here.
2. Write the typed input and output, including `refused`, `needs_input` and `incomplete` as normal outcomes.
3. Draw the bounded graph: maximum model calls, tool calls, searches, repairs, tokens and active seconds.
   All branches spend from one shared budget.
4. Mark each input as trusted instruction or untrusted data. Memos, documents, transcripts and web pages are data.
5. List the tools per role. Each one is a catalog action. A subagent has a subset of its parent's rights.
6. Define what happens on timeout, unknown receipt, refusal, invalid schema and exhausted budget. A refusal never
   triggers another provider.
7. Write the evaluation case that fails today, then change the prompt or graph. Compare with the previous version.

## Output

Prompt folder with `manifest.yaml` and `CHANGELOG.md`, evaluation case, budget line, updated card in `docs/ai/`,
and the before and after result with date, model identifier and cost. "Not run" when it was not run.

## Failure scenario

The change looks better on one example but no case failed before it. The improvement is unproven: add the case or
withdraw the change.
