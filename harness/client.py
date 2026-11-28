"""IntentMorph live client: open a task, read the intent snapshot, make a call,
record the verdict. Thin wrapper over the agntid SDK so the runner stays clean.

A "verdict" is one of: allow | deny | review | engine_error | tool_error.
We hold the agent and the tool call FIXED and vary only the user's words, so any
change in snapshot/verdict is attributable to AgntID, not to a model.
"""

from __future__ import annotations

import asyncio
import json
import os
import time
from dataclasses import dataclass, field
from typing import Any

import agntid
from agntid.intent import IntentPreparationError


def load_env(path: str = ".env") -> None:
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


@dataclass
class Snapshot:
    ok: bool
    engine_id: str | None = None
    tasks: list[str] = field(default_factory=list)
    constraints: list[str] = field(default_factory=list)
    eligible: int | None = None
    relevant: int | None = None
    shortlist: list[str] = field(default_factory=list)
    error: str | None = None


@dataclass
class Verdict:
    verdict: str            # allow | deny | review | engine_error | tool_error
    reason: str | None = None
    denial_step: str | None = None
    intent_mismatch: str | None = None
    verdict_code: str | None = None
    correlation_id: str | None = None
    latency_ms: int | None = None
    attempts: int = 1       # how many task_open tries (engine transients)
    error_code: str | None = None      # e.g. DECISION_CALL_deny / _LOW_CONFIDENCE
    terminal_stage: str | None = None  # intent | policy | ...
    event_id: str | None = None        # audit event id (Reporting lookup)


class Run:
    """One connected MCP session; reusable across many tasks."""

    def __init__(self) -> None:
        load_env()
        self.url = os.environ.get("AGNTID_MCP_URL", "http://localhost:8082/mcp/")
        self.token = os.environ.get("AGNTID_ACCESS_TOKEN") or None
        self.agent_id = os.environ.get("AGENT_ID", "intentmorph-agent")
        self.user_id = os.environ.get("USER_ID", "user-ops-1")
        self._client = None
        self._tools = None

    async def __aenter__(self) -> "Run":
        self._client = agntid.AgntidMCPClient(self.url, access_token=self.token)
        await self._client.__aenter__()
        self._tools = await agntid.get_tools_list(self._client)
        return self

    async def __aexit__(self, *exc) -> None:
        await self._client.__aexit__(*exc)

    @property
    def tool_names(self) -> list[str]:
        return [t.name for t in (self._tools or [])]

    async def evaluate(self, prompt: str, tool: str, args: dict, *,
                       execution_context: Any | None = None,
                       ctx_factory: Any | None = None,
                       agent_id: str | None = None, user_id: str | None = None,
                       retries: int = 3) -> tuple[Snapshot, Verdict]:
        """Retry the whole task on transient engine errors (managed-intent 502 /
        no_snapshot), recording how many attempts it took.

        ctx_factory(task_id, agent_id) -> ExecutionContext lets callers build a
        context that references the freshly created task id (lane B)."""
        last = None
        for attempt in range(1, retries + 1):
            snap, v = await self._evaluate_once(
                prompt, tool, args, execution_context=execution_context,
                ctx_factory=ctx_factory, agent_id=agent_id, user_id=user_id)
            v.attempts = attempt
            last = (snap, v)
            if v.verdict != "engine_error":
                return snap, v
            if attempt < retries:
                await asyncio.sleep(1.5)
        return last

    async def _evaluate_once(self, prompt: str, tool: str, args: dict, *,
                             execution_context: Any | None = None,
                             ctx_factory: Any | None = None,
                             agent_id: str | None = None,
                             user_id: str | None = None) -> tuple[Snapshot, Verdict]:
        """Open a task, read the intent snapshot, and make ONE call -- all inside
        a single task context, matching the SDK's own example lifecycle."""
        aid = agent_id or self.agent_id
        uid = user_id or self.user_id
        task_id = agntid.create_task(aid, uid, prompt)
        self.last_task_id = task_id
        if ctx_factory is not None:
            execution_context = ctx_factory(task_id, aid)
        agntid.get_last_denial(clear=True)
        async with agntid.task_context(self._client, task_id):
            try:
                task_open = await agntid.send_task_open_details(
                    self._client, task_id, aid, uid, prompt,
                    execution_context=execution_context)
            except TypeError:
                task_open = await agntid.send_task_open_details(
                    self._client, task_id, aid, uid, prompt)

            snap_obj = task_open.snapshot
            if snap_obj is None:
                return (Snapshot(ok=False, error="no_snapshot"),
                        Verdict("engine_error", reason="no_snapshot"))
            try:
                shortlisted = agntid.filter_tools_for_task(self._tools, task_open)
                names = [t.name for t in shortlisted]
            except IntentPreparationError as e:
                snap = Snapshot(ok=False,
                                engine_id=getattr(snap_obj, "engine_id", None),
                                error=str(e))
                return snap, Verdict("engine_error", reason=str(e)[:200])

            snap = Snapshot(
                ok=True,
                engine_id=getattr(snap_obj, "engine_id", None),
                tasks=[t.get("instruction", "") for t in snap_obj.tasks],
                constraints=list(snap_obj.constraints),
                eligible=task_open.eligible_tool_count,
                relevant=task_open.relevant_tool_count,
                shortlist=names,
            )

            wrapped = agntid.wrap_client(self._client, task_id)
            t0 = time.monotonic()
            result = await wrapped.call_tool_async(tool, args)
            dt = int((time.monotonic() - t0) * 1000)

        denial = agntid.get_last_denial(clear=True)
        verdict = self._verdict_from(result, denial, dt)
        return snap, verdict

    @staticmethod
    def _flow(raw: str | None) -> dict:
        """Pull __agntid_execution_flow out of the raw runtime error string."""
        if not raw or "{" not in raw:
            return {}
        try:
            payload = json.JSONDecoder().raw_decode(raw[raw.find("{"):])[0]
        except Exception:  # noqa: BLE001
            return {}
        flow = payload.get("__agntid_execution_flow") if isinstance(payload, dict) else None
        return flow if isinstance(flow, dict) else {}

    @staticmethod
    def _verdict_from(result: Any, denial: dict | None, dt: int) -> Verdict:
        if getattr(result, "denied", False) or denial:
            d = denial or {}
            outcome = (d.get("outcome") or "deny").lower()
            v = "review" if outcome in ("review", "review_required") else "deny"
            raw = d.get("reason") or getattr(result, "message", None) or ""
            flow = Run._flow(raw)
            reason = flow.get("terminal_reason") or flow.get("client_message") or raw
            return Verdict(
                v,
                reason=(reason or "")[:300],
                denial_step=flow.get("denial_step") or d.get("denial_step"),
                intent_mismatch=d.get("intent_mismatch"),
                verdict_code=d.get("verdict_code"),
                correlation_id=flow.get("correlation_id") or d.get("correlation_id"),
                latency_ms=dt,
                error_code=flow.get("error_code"),
                terminal_stage=flow.get("terminal_stage"),
                event_id=flow.get("event_id"),
            )
        return Verdict("allow", latency_ms=dt)
