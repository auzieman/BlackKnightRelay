# Relay roadmap

## Development preview

The router supports local llama.cpp aliases, token budgeting and streaming. Arena supports two sequential text responses and a human vote. The offline CLI evaluates proposed costs and stores project and ticket notes.

## Next experiments

| Priority | Experiment | Evidence required |
| --- | --- | --- |
| 1 | Validate Zed and llama.cpp on real hardware | Record model, server build, context per slot, time to first token and one overflow case. Confirm the active request survives. |
| 2 | Reuse history summaries | Replay edited and branched conversations. Measure saved inference calls and verify isolation between projects, templates and models. |
| 3 | Exchange handoffs with AI Worker and Kanboard | Start with a dry run. Replaying an event produces one sanitized note. Ticket text cannot grant execution authority. |
| 4 | Enforce a spending limit before paid escalation | Race two reservations against one remaining balance. Reject overspending and expired approvals. Reconcile actual cost and release unused funds. |
| 5 | Compare model performance by task | Save scores only by explicit opt-in. Include ties, failed runs and measured completion quality. |

These are proposed experiments. Relay currently makes no paid provider requests and sends no ticket updates.
