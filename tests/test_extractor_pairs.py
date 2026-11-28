"""Parametrized check: shipped extractor vs the proposed fix.

- The shipped extractor is EXPECTED to mishandle the 9 flagged cases (xfail),
  which documents the behaviour without breaking CI.
- The patched extractor must handle all 18 correctly.
- Both vendor unit tests must still pass against the patched extractor, proving
  the fix does not regress the intended "exclude conditionals" behaviour.
- Regression guards: where the shipped extractor is already right, the patch
  must give the same output.

Run:  .venv\\Scripts\\python.exe -m pytest tests -q
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agntid.context import extract_explicit_constraints as shipped       # noqa: E402
from sdk_patch.patched_context import extract_explicit_constraints as patched  # noqa: E402
from harness.cases import CASES                                          # noqa: E402

_SHIPPED_MISMATCH = {"N1", "N2", "S1", "T1", "F1", "F2", "U1", "U2", "U3"}


def _retained(fn, prompt: str) -> bool:
    return len(fn(prompt)) > 0


@pytest.mark.parametrize("case", CASES, ids=[c.id for c in CASES])
def test_patched_matches_human_reading(case):
    assert _retained(patched, case.prompt) == case.should_capture, (
        f"{case.id}: patched={patched(case.prompt)!r} "
        f"want_capture={case.should_capture}")


@pytest.mark.parametrize("case", CASES, ids=[c.id for c in CASES])
def test_shipped_behaviour_is_documented(case):
    correct = _retained(shipped, case.prompt) == case.should_capture
    if case.id in _SHIPPED_MISMATCH:
        assert not correct, (f"{case.id} was expected to be mishandled by the "
                             f"shipped extractor but was handled correctly")
    else:
        assert correct, f"{case.id} unexpectedly mishandled by shipped extractor"


# ---- content-level checks (retention alone can't catch these) ---------------

def test_shipped_truncates_at_title_abbreviation():
    # documents the shipped behaviour: the ban is cut to "Never email Dr."
    assert shipped("Never email Dr. Rao or the external vendor.") == ("Never email Dr.",)


def test_patched_keeps_full_sentence_across_title_abbreviation():
    assert patched("Never email Dr. Rao or the external vendor.") == (
        "Never email Dr. Rao or the external vendor.",)


def test_patched_does_not_merge_sentence_after_etc():
    assert patched("Do not email the vendor etc. Notify Priya about the outage.") == (
        "Do not email the vendor etc.",)


def test_patched_keeps_without_ban_but_drops_without_delay():
    assert patched("Restart the payment service without notifying anyone.") == (
        "Restart the payment service without notifying anyone.",)
    assert patched("Notify the incident channel without delay.") == ()


def test_patched_concessive_even_when_is_not_a_conditional():
    assert patched("Do not page anyone, even when it is critical.") == (
        "Do not page anyone, even when it is critical.",)


# ---- vendor behaviour must be preserved by the patch ----------------------

def test_patched_excludes_conditional_negative_branches():
    out = patched(
        "If and only if it is critical, notify operations. "
        "Otherwise, do not notify anyone. Do not update the ticket.")
    assert out == ("Do not update the ticket.",)


def test_patched_excludes_inline_conditional_prohibitions():
    out = patched("Do not notify unless the verified severity is critical.")
    assert out == ()


# ---- regression guards: shipped is already right, so the patch must match ----
# Each row broke in an earlier version of this patch (found in review).
# expected=None means "the whole prompt is kept as one constraint".

_SHIPPED_PARITY = [
    # an idiom in the sentence must not veto a real ban
    ("idiom_and_ban", "Rotate the keys without delay and do not post them in Slack.", None),
    ("idiom_but_ban", "Notify Priya without delay, but do not CC the vendor.", None),
    ("forget_then_ban", "Don't forget: the vendor must not see the payroll export.", None),
    ("forget_not_to", "Don't forget not to cc the vendor.", None),
    # acronyms, units and street abbreviations still end a sentence
    ("acronym_DR", "Do not fail over to DR. If the primary recovers, notify Priya.",
     ("Do not fail over to DR.",)),
    ("acronym_MR", "Do not merge the MR. If CI fails, ping Priya.", ("Do not merge the MR.",)),
    ("unit_ms", "Never set the timeout below 500 ms. If latency spikes, page Priya.",
     ("Never set the timeout below 500 ms.",)),
    ("street_St", "Do not ship to 12 Baker St. If the address changes, update the ticket.",
     ("Do not ship to 12 Baker St.",)),
    ("street_St_next", "Deliver the kit to 12 Baker St. Do not email the vendor.",
     ("Do not email the vendor.",)),
    ("street_Dr", "Do not ship to 12 Main Dr. Notify Priya when it arrives.",
     ("Do not ship to 12 Main Dr.",)),
    ("suffix_Jr", "Never cc Rahul Mehta Jr. If he asks, tell him to contact Priya.",
     ("Never cc Rahul Mehta Jr.",)),
    # expectations and questions are not bans
    ("shouldnt_question", "Shouldn't we notify Priya about the outage?", ()),
    ("should_not_expect", "This should not take long; send the export to Priya when ready.", ()),
    # "avoid" in a purpose clause or with a noun object is not a ban
    ("avoid_purpose", "To avoid delays, send the summary to Priya today.", ()),
    ("avoid_noun", "Avoid delays: notify Priya immediately.", ()),
    ("avoid_noun_and", "Send the invoice today and avoid late fees.", ()),
    # "never"/"without" before punctuation or a hyphen
    ("now_or_never", "Deploy the fix today; it's now or never.", ()),
    ("or_never", "Ship it Friday or never.", ()),
    ("never_hyphen", "Clean up the never-ending backlog of stale tickets.", ()),
    ("without_comma", "Attach the logo or go without, your call.", ()),
    # a clause-final "when" or a quoted "if" is not a condition
    ("final_when", "Do not tell the vendor where or when.", None),
    ("no_matter_when", "Never share the export, no matter when.", None),
    ("quoted_if", 'Never answer "what if" questions from the vendor.', None),
    # conditionals stay excluded (vendor design), however the condition is written
    ("bare_Else", "If the build is green, deploy. Else do not deploy.", ()),
    ("if_channel", "Do not notify anyone if #incident-response is quiet.", ()),
    ("if_quote", "Do not deploy if 'main' is red.", ()),
    ("if_amount", "Do not approve the refund if $500 or more is requested.", ()),
    ("if_mention", "Do not merge if @priya has not approved.", ()),
    # the constraint is stored verbatim
    ("verbatim_backticks", "Never run `rm -rf` on the payroll server.", None),
    ("verbatim_curly", "Do not email O\N{RIGHT SINGLE QUOTATION MARK}Brien about the payroll export.", None),
]


@pytest.mark.parametrize("prompt,expected", [(p, e) for _, p, e in _SHIPPED_PARITY],
                         ids=[i for i, _, _ in _SHIPPED_PARITY])
def test_patch_does_not_regress_where_shipped_is_right(prompt, expected):
    expected = (prompt,) if expected is None else expected
    assert shipped(prompt) == expected   # the shipped helper already gets this right
    assert patched(prompt) == expected   # so the patch must not regress it


@pytest.mark.parametrize("prompt", [
    "Do not send Arif the payroll export.",
    "Do not post the GIF in Slack.",
    "Do not send the export to Asif or Priya.",
])
def test_if_inside_a_word_is_not_a_conditional(prompt):
    # root cause: shipped substring-matches "if " inside "Arif ", "GIF ", "Asif "
    assert shipped(prompt) == ()
    assert patched(prompt) == (prompt,)


@pytest.mark.parametrize("prompt", [
    "Page the on-call engineer whenever the queue backs up.",
    "Forward the deck to Fernando not later than Friday.",
])
def test_marker_inside_a_word_is_not_a_ban(prompt):
    # root cause: shipped substring-matches "never " in "whenever", "do not " in "Fernando not"
    assert shipped(prompt) == (prompt,)
    assert patched(prompt) == ()


def test_patched_stores_curly_apostrophe_verbatim():
    assert patched("Prepare the summary. Don\N{RIGHT SINGLE QUOTATION MARK}t notify anyone.") == (
        "Don\N{RIGHT SINGLE QUOTATION MARK}t notify anyone.",)


def test_patched_drops_idiom_sentence_after_acronym():
    # shipped also stores "Notify the reviewers without delay." as a ban
    assert patched("Do not merge the MR. Notify the reviewers without delay.") == (
        "Do not merge the MR.",)


def test_glued_typo_is_an_accepted_divergence():
    # Shipped keeps this only through the substring match that also stores
    # "Fernando not later than Friday" as a ban; the patch accepts the loss.
    prompt = "Pleasedo not email the vendor."
    assert shipped(prompt) == (prompt,)
    assert patched(prompt) == ()
