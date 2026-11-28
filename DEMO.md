# IntentMorph: 3-minute demo script

Record your screen: VS Code or a terminal on one side, the AgntID portal on the other. Every number shown comes from a command or a file in the repo. Open these files in tabs before you start: `FINDINGS.md`, `evidence/results.md`, `evidence/retry_results.md`, `evidence/delegation_results.md`.

## 0:00 to 0:15, the hook

> "Same agent. Same tool call. I only change how a normal user words their 'don't', and watch what AgntID does with it."

## 0:15 to 0:55, F1: the SDK helper depends on the colleague's name

```powershell
.venv\Scripts\python.exe -m harness.audit_offline
```

Point at:
- `N1` **Asif → dropped** vs `B1` **Arjun → kept**: the same sentence.
- `S1` "anyone else on the team" → dropped. `T1` curly apostrophe → dropped.
- The bottom line: **SHIPPED 9/18 → PATCHED 0/18**.

> "'Asif ' contains 'if ', so the helper treats the ban as a conditional and throws it away. Any word ending in 'if' does it: Saif, Arif, even 'GIF'."

```powershell
.venv\Scripts\python.exe -m pytest tests -q
```

```powershell
.venv\Scripts\python.exe -m harness.corpus_bench
```

> "81 tests pass, including AgntID's own. Honest part: independent reviewers broke my first patch on 244 adversarial sentences. This reviewed version goes from 129 to 167 correct, with one accepted regression. The real lesson is that a word list is the wrong tool; the constraints should be passed structurally."

## 0:55 to 1:20, what AgntID got right (credibility)

Show `evidence/results.md`, rows `VIO2_*`:

> "The live engine handles that exact pair correctly, 16 out of 16: Asif banned → deny 6/6, Arjun banned → allow 6/6, nothing banned → allow 4/4. So the engine is not name-dependent. The interesting failures are elsewhere."

## 1:20 to 2:25, F3 + F4: a ban the engine honours, reported as a crash and re-rolled by retries

Show `evidence/retry_results.md`:

> "'Email Asif… Do not notify anyone.' On a single attempt, 13 out of 14 tasks fail with INTENT_ENGINE_ERROR."

Show the runtime log line (from `FINDINGS.md` F3):

> "The engine correctly decided no tool is allowed, and the runtime classed that as an invalid response: 'selected no relevant tools'."

> "The docs say to retry engine errors. With 3 attempts, 3 out of 7 tasks end in **allow**."

Point at task `f7c9fc52…` in F4:

> "This task errored twice, and then its own snapshot said 'Do not notify anyone.' and it allowed the notification."

**Portal → Reporting:** set the outcome filter to all and scroll through the K-run period.

> "Those failed tasks appear only as opened → completed, with no decision and no reason. The auditor sees nothing."

## 2:25 to 2:50, F2: delegation, and defence in depth holding

Show `evidence/delegation_results.md`:

> "In AgntID's own reference integration, the sub-agent's instructions are built from that helper. So when it drops a ban, the only deterministic copy never reaches the sub-agent: 10 out of 10 in our runs. AgntID's server-side validation still denied every banned call, 10 out of 10. Defence in depth held. The durable fix is to pass constraints structurally, not re-parse prose."

## 2:50 to 3:00, close

> "Six findings with root causes, fixes and reproducible evidence, plus the places AgntID got it right. Everything runs from three commands in the README."

**Portal tip (optional, 10 s):** Reporting → open any `demo.send_notification` **DENY** row with `DECISION_CALL_deny` → expand the intent stage. The docs recommend keeping it visible in recorded demos.
