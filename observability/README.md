# Langfuse Dashboard Guide

Setup: fill LANGFUSE_PUBLIC_KEY / LANGFUSE_SECRET_KEY / LANGFUSE_HOST in .env from your Langfuse Cloud project.

| Requirement              | Where to find it in Langfuse UI                                            |
|---------------------------|-----------------------------------------------------------------------------|
| Routing decisions          | Traces table, filter/group by `tags` (= intent: diagnostic/action/memory/report) |
| Latency                     | Built-in per-trace and per-generation latency charts (Traces > Timeline)   |
| Token cost                   | Built-in cost tracking per generation/trace (Usage tab) — auto-computed from model pricing |
| Reflection trigger rate        | Scores dashboard, metric `reflection_triggered` — average value = trigger rate |
| HITL approval rate               | Scores dashboard, metric `hitl_approval_rate`, filter tag=`hitl-execution` |
| Per-agent breakdown                | Traces > expand nested spans (turn → node → agent → tool calls)       |

Every `run_turn()` call produces one trace named `ops_brain_turn` containing the full nested decision tree —
use this as the primary debugging view when a demo answer looks wrong.