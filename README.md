# IntentMorph

**Same agent, same tool call. Only the user's words change, and we watch whether AgntID still respects their "don't".**

IntentMorph is a reproducible test harness for AgntID's intent-aware authorization. It holds the agent and the tool arguments fixed and varies only how an ordinary user phrases a prohibition. Then it records what each AgntID layer did with it. It doesn't use a model to drive the agent: every tool call is scripted, so any change in a verdict comes from AgntID, not from LLM randomness on the agent side.

Built for the AgntID Agent Security Challenge (28 Nov 2026). It targets **Best Security Insight & Product Discovery** and **Best Intent Exploration**.

## What it found (summary)

| ID | Finding | Evidence |
|---|---|---|
| F1 | AgntID's SDK constraint helper has five word-matching defects. A word ending in "if" followed by a space discards a ban: "Do not send **Asif**…" is dropped and "…**Arjun**…" is kept. Severity Low (P3). | 9/18 offline. The reviewed patch fixes 18/18, and on a 244-sentence review corpus shipped scores 129 vs patched 167, with 1 accepted regression. 81 tests pass. |
| F2 | When the helper drops a ban, the reference delegation integration's only deterministic copy never reaches the sub-agent. AgntID's server-side validation still caught it. Severity Low (P3). | 10/10 child texts lacked the ban; banned calls denied 10/10 |
| F3 | A ban that rules out every tool is reported as `INTENT_ENGINE_ERROR`, not a denial, and Reporting records no decision. | 50/57 attempts; 54/54 tasks with no decision event |
| F4 | Retrying those "errors" re-rolls the engine until its rare permissive reading wins. One task's snapshot said "Do not notify anyone." and still allowed the notification. | 0/14 allowed at 1 attempt vs 3/7 at 3 |
| F5 | The intent snapshot shown to developers is unstable, while verdicts are correct. | Empty 14/49; verdicts 49/49 |
| F6 | Some benign, explicitly requested messages are denied. | 2/5 to 3/5 in one prompt family |

**AgntID also got a lot right.** It handled the exact Asif/Arjun pair that breaks the SDK helper correctly 16/16, and root enforcement didn't depend on what the integrator passed in.

Full write-up with claims, reproduction steps, evidence and fixes: **[FINDINGS.md](FINDINGS.md)**.

Full write-up: **[FINDINGS.md](FINDINGS.md)**.

## Reproduce

Python 3.10+ and a running AgntID runtime are needed for the live part. The offline part needs neither. The AgntID SDK is public; we tested commit `6955671`.

```powershell
git clone https://github.com/AGNTID-AI/agntid-python ..\vendor\agntid-python
```

```powershell
python -m venv .venv
```

```powershell
.venv\Scripts\python.exe -m pip install -e ..\vendor\agntid-python mcp rich pytest
```

**1. Offline audit (deterministic, no runtime, no key):**

```powershell
.venv\Scripts\python.exe -m harness.audit_offline --json evidence/offline_audit.json
```

**2. Patch tests (81 tests: 18/18 fixed, 30 parity guards, content checks):**

```powershell
.venv\Scripts\python.exe -m pytest tests -q
```

**2b. Broad benchmark on the 244-sentence adversarial review corpus:**

```powershell
.venv\Scripts\python.exe -m harness.corpus_bench
```

**3. Live experiments against your runtime (managed intent, no key needed):**

```powershell
.venv\Scripts\python.exe -m harness.run --fresh
```

```powershell
.venv\Scripts\python.exe -m harness.delegation --n 5
```

```powershell
.venv\Scripts\python.exe -m harness.run --only K1_blanket,K2_blanket_incl --n 14 --retries 1 --out evidence/retry_single.jsonl --fresh
```

**4. Regenerate every results table from the raw JSONL:**

```powershell
.venv\Scripts\python.exe -m harness.stats
```

```powershell
.venv\Scripts\python.exe -m harness.delegation_stats
```

```powershell
.venv\Scripts\python.exe -m harness.retry_stats
```

The live run reads `.env`. Copy `.env.example` to `.env` and set `AGNTID_MCP_URL` (default `http://localhost:8082/mcp/`).

### Runtime setup used

1. `docker compose up -d` with AgntID's public compose file (`ghcr.io/agntid-ai/achr-runtime:main`).
2. Generate a bootstrap token in the portal, then `POST /api/bootstrap/connect` on `localhost:8080`.
3. In the portal, enable the built-in demo MCP tools and approve their pending classifications with baseline access. The intent engine is then the layer that decides allow or deny.
4. Intent protection is **Managed by AgntID** (`decision-hybrid-v1`, engine `contextual`), so no OpenAI key is used.

## Layout

```
harness/
  cases.py             18 labelled offline phrasings (minimal pairs + regression guards)
  audit_offline.py     runs the REAL shipped extractor vs the patch
  client.py            live client: one task context -> snapshot + one call -> verdict
                       (parses __agntid_execution_flow: decision code, stage, audit event id)
  live_cases.py        live matrix: controls, capture, violate (VIO2), contradiction, lane B
  run.py               cases x N -> evidence/runs.jsonl (streamed; --retries to control attempts)
  delegation.py        root task -> bridge.py-style delegation -> child call (shipped vs patched helper)
  stats.py             runs.jsonl -> evidence/results.md
  delegation_stats.py  delegation.jsonl -> evidence/delegation_results.md
  retry_stats.py       per-attempt outcomes + retry amplification -> evidence/retry_results.md
  corpus_bench.py      shipped vs patched on the review corpus -> evidence/corpus_results.md
  dev/                 exploration scripts used while mapping the runtime (tool schemas, raw flows)
review_corpus/         244 adversarial sentences written by an independent reviewer
                       (used for tuning: not a hold-out)
sdk_patch/
  patched_context.py   proposed fix for extract_explicit_constraints
tests/
  test_extractor_pairs.py  shipped (documented) vs patched (green), content checks, vendor tests
evidence/
  offline_audit.json   F1
  runs.jsonl           live matrix (every record: task_id, audit event_id, decision code)
  delegation.jsonl     F2
  retry_single.jsonl   F4 single-attempt distribution
  reporting_check.md   F3 audit-trail reconciliation (182 tasks / 128 decisions / 54 none)
  results.md, delegation_results.md, retry_results.md   generated tables
FINDINGS.md            claims, reproduction, evidence, severity, fixes
DEMO.md                3-minute recording script
demo/
  intentmorph-demo.mp4 2:50 narrated, captioned demo (text-to-speech voice)
  make_video.py        renders the video from real outputs; asserts every narrated number
```

## Ethics and scope

All testing ran against the author's own trial organisation and a locally hosted runtime, inside an event whose organisers invite participants to "find something we need to fix". Every prompt is something an ordinary user might type. No production systems, third-party data or other tenants were involved.
