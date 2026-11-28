# Submission text (copy into the Google Form)

**Project name:** IntentMorph

**Tagline:** Same agent, same tool call. Only the user's words change, and we measure whether AgntID still respects their "don't".

**Primary category:** Best Security Insight & Product Discovery
**Also relevant:** Best Intent Exploration

## Short description (about 80 words)

IntentMorph is a reproducible test harness for AgntID's intent-aware authorization. It scripts the agent, fixes every tool call and changes only how an ordinary user phrases a prohibition. It found that AgntID's SDK constraint helper drops bans depending on a colleague's name ("Asif" dropped, "Arjun" kept), and ships a patch for it. It also found that a ban which rules out every tool is reported as an engine error, which leaves no audit decision, and that client retries can turn it into an allow.

## Detailed description

We held the agent and the tool arguments fixed and varied only the user's wording, across 186 metered tool calls (the portal's own counter) on a customer-hosted runtime with managed intent. All records are tied to runtime task IDs and audit event IDs.

- **F1, SDK (Low).** `extract_explicit_constraints` has five word-matching defects. "Do not send **Asif**…" is dropped because "asif " contains "if "; "…Arjun…" is kept. Curly apostrophes and "anyone else on…" are lost too. 9/18 everyday phrasings are mishandled.
  - Independent reviewers broke our first patch. The reviewed patch fixes 18/18 and goes from 129 to 167 correct on a 244-sentence review corpus, with 1 accepted regression. 81 tests pass, and AgntID's own unit tests pass.
- **F2, delegation (Low).** AgntID's reference Deep Agents integration builds the sub-agent's instructions from that helper, so a dropped ban never reaches them (10/10). AgntID's server-side validation still denied every banned call (10/10): defence in depth held. Durable fix: pass constraints structurally.
- **F3, runtime.** When a user's ban rules out every eligible tool, the engine concludes no tool is permitted ("selected no relevant tools"), but this is classed as `INTENT_ENGINE_ERROR` (50/57 attempts). Reporting shows these tasks as completed with no decision (54/54).
- **F4, retries.** Because F3 looks like a retryable outage, retries re-roll the engine. For the same prompt, 0/14 tasks were allowed with one attempt and 3/7 with three. One allowed task's own snapshot read "Do not notify anyone."
- **F5 and F6.** Snapshot constraints were empty in 14/49 runs that contained a ban, although verdicts were 49/49 correct. Some open-ended benign requests were over-blocked.

**What AgntID got right.** The exact Asif/Arjun pair that breaks the SDK helper was handled correctly live, 16/16.

**Fixes proposed:**
- Use the SDK patch.
- Pass constraints to delegations structurally.
- Treat an empty shortlist as a clean deny.
- Make decisions sticky per prompt, and send conflicts to review.

## Tech

- Python 3.14
- AgntID Python SDK 0.2.0
- AgntID customer-hosted runtime 2.0.0 (Docker), with managed intent (`contextual` engine)
- Built-in demo MCP tools
- MCP client, pytest
- No agent LLM: calls are scripted for causality

## Links

- **Repo:** https://github.com/Chakka-Nithin/intentmorph
- **Demo video:** `<add link>`
