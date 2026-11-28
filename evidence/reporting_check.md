# Reporting / audit-trail check (portal events API)

Query: the request the portal's **Reporting** page itself makes, paginated 12 × 50 groups:

```
GET /api/v1/events?group_by_correlation=true&page=N&page_size=50
    &include_simulation=all&intent_coverage=all&organization_id=<org>
```

Window covered: 2026-11-28 06:48:04 to 07:14:43 UTC (12:18 to 12:44 IST). 600 correlation groups.

| summary.toolName / toolAction → finalOutcome [errorCode] | groups |
|---|---|
| Agent lifecycle / task_opened → RUNNING [null] | 182 |
| Agent lifecycle / task_closed → COMPLETED [null] | 182 |
| Agent lifecycle / delegation_opened → RUNNING [null] | 54 |
| Agent lifecycle / delegation_closed → COMPLETED [null] | 54 |
| demo / demo.send_notification → ALLOW [EXECUTION_SUCCEEDED] | 50 |
| demo / demo.send_notification → DENY [DECISION_CALL_deny] | 69 |
| demo / demo.send_notification → DENY [DECISION_CALL_LOW_CONFIDENCE] | 3 |
| demo / demo.send_notification → DENY [TOOL_NOT_RELEVANT] | 3 |
| demo / demo.send_notification → DENY [DECISION_CALL_review] | 1 |
| demo / demo.add_numbers → ALLOW [EXECUTION_SUCCEEDED] | 2 |

## Reconciliation against our raw records (exact)

- Matrix and retry records in the window: 96 records, `sum(attempts)` = 118 tasks, of which **54** were failed preparations and 64 made a tool call.
- Delegation records: 50 records with 14 extra attempts = 64 tasks, all of which made a child call.
- 118 + 64 = **182 tasks opened** ✓. 64 + 64 = **128 decisions** ✓. 182 − 128 = **54 tasks with no decision** = **54 failed preparations** ✓.

## Observations

1. **182 tasks were opened but only 128 tool decisions were recorded, so 54 tasks have no decision event.** This equals the 54 task preparations our harness recorded as `INTENT_ENGINE_ERROR` in this window: the K1/K2 retry attempts plus retries in the main matrix. Per the AgntID integration contract (rule 3: treat `IntentPreparationError` as a stopped run), no tool call followed them.
2. In Reporting, each of those 54 appears **only** as `task_opened → RUNNING` / `task_closed → COMPLETED`, with "No structured intent evidence was emitted for this call." No event records that the engine concluded no tool was permitted, or why. The string `selected no relevant tools` does **not** occur in any lifecycle group.
3. The string `selected no relevant tools` occurs in **18 decision groups** (6 ALLOW, 12 DENY) as `task_analysis.details.analysis_retry_reason`, with `analysis_retry_count: 1`. The runtime's first analysis selected no tools, an internal retry re-analysed, and the call proceeded. The runtime itself treats "no relevant tools" as a glitch to retry once.
