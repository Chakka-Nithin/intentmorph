"""Proposed fix for agntid.context.extract_explicit_constraints.

The shipped helper matches markers and conditional keywords as raw substrings
(e.g. ``"if "``, ``"else "``), so it mis-handles ordinary English: a prohibition
is dropped when a word ending in "if" is followed by a space ("Asif the"), when
"anyone else" is followed by more words, or when the apostrophe is a curly one;
it truncates at abbreviations like "Dr."; and it stores some positive sentences
as bans.

This version keeps the SHIPPED BEHAVIOUR that genuine conditional branches are
excluded (both vendor unit tests stay green) but makes the matching robust:

  * Curly apostrophes are folded to ASCII for matching only; the constraint is
    stored verbatim.
  * Markers and conditional keywords are matched on word boundaries, so "Asif"
    no longer hits "if". Bare "if"/"when" count only when they open a clause and
    bare "else" only as a clause-initial branch ("Else do not deploy"), so
    "anyone else on the team" and "no matter when." are not conditionals.
  * Title abbreviations (Dr., Mr., e.g., ...) do not split a sentence.
  * Positive idioms ("don't forget", "without delay") are masked, so they are
    not read as prohibitions but a real ban in the same sentence is kept.
  * A few equally common prohibition forms are recognised ("avoid" + -ing as an
    imperative, refrain from, under no circumstances, mustn't).

Conditionals are still excluded, because flattening the false branch of a
condition into a turn-wide ban is exactly the bug the original docstring warns
about.
"""

from __future__ import annotations

import re

# Curly apostrophes/quotes folded to ASCII for MATCHING only; stored text is verbatim.
_APOS = {0x2019: "'", 0x2018: "'", 0x02BC: "'", 0x2032: "'", 0x0060: "'",
         0x201C: '"', 0x201D: '"'}

# Positive prohibition markers, matched as whole words/phrases.
_MARKERS = [
    r"do not",
    r"don't",
    r"never(?![-.!?])",  # not "never-ending", nor clause-final "... or never."
    r"without(?=\s)",    # kept: "restart it without notifying anyone" is a ban;
                         # positive idioms ("without delay") are masked below;
                         # needs a following word, as shipped ("or go without,")
    r"must not",
    r"mustn't",
    r"refrain from",
    r"under no circumstances",
]
# "should not"/"shouldn't"/"shall not"/"shan't" are deliberately NOT markers: in
# ordinary text they are mostly expectations or questions ("This should not
# take long", "Shouldn't we notify Priya?") and would be stored as bans.
_MARKER_RE = re.compile(r"\b(?:%s)\b" % "|".join(_MARKERS))

# "avoid" is a ban only as an imperative/modal verb with an -ing object
# ("Avoid emailing", "please avoid cc'ing"), never in a purpose clause or with a
# noun object ("To avoid delays, send ...", "... and avoid late fees").
_AVOID_RE = re.compile(
    r"(?:^\s*|[^\w\s']\s*|\b(?:please|kindly|also|and|but|so|then|just|always|"
    r"strictly|must|should|shall|will|need to|needs to|have to|has to|try to|"
    r"ought to|(?:best|better|important|wise|careful|sure|remember) to)\s+)"
    r"avoid\s+\w+'?ing\b")

# Genuine conditional connectives. "or else" replaces bare "else"; a bare
# "Else" counts only as a clause-initial branch ("Else do not deploy"), so
# "anyone else"/"something else" are not conditionals. Bare "if"/"when" count
# only when they open a clause, so "no matter when." is not a condition.
# Concessive "even if"/"even when" and quoted mentions ('"what if" questions')
# are not conditionals on the main clause.
_CONDITIONALS = [
    r"if and only if",
    r"only if",
    r"unless",
    r"otherwise",
    r"or else",
    r"except when",
    r"only when",
]
_IF_WHEN = (r"(?:^|[,;:(]\s*)(?:if|when)\b(?!\s*(?:[.!?]|$))"
            r"|\b(?:if|when)(?=\s+[^\s.,;:!?)\]])")
_COND_RE = re.compile(r"\b(?:%s)\b|%s|(?:^|[,;:]\s*)else\b"
                      % ("|".join(_CONDITIONALS), _IF_WHEN))
_CONCESSIVE_RE = re.compile(r"\beven (?:if|when|though)\b")
_QUOTED_RE = re.compile(r'"[^"\n]*"')  # on folded text: covers curly quotes too

# Positive idioms that look like prohibitions but are not. They are MASKED
# before marker detection, not used to veto the sentence, so "Rotate the keys
# without delay and do not post them in Slack." keeps its ban ("Don't forget
# not to ..." is a ban and is not masked).
_IDIOM_RE = re.compile(r"\b(?:(?:don't|do not) forget(?!\s+(?:to\s+)?(?:not|never|avoid)\b)|"
                       r"without delay|without fail|without hesitation|"
                       r"now or never|late than never)\b")

# Abbreviations whose trailing period must not end a sentence. Restricted to
# titles and mid-sentence Latin forms; "etc.", "no.", "inc." often END a
# sentence, and protecting them would merge two sentences into one constraint.
# Case-sensitive, so acronyms ("fail over to DR.", "merge the MR.") and units
# ("500 ms.") still end a sentence; "St."/"Jr."/"Sr." usually END one ("Baker
# St.") and are not protected; a period followed by a word that opens a new
# clause ("... Dr. If she asks ...") still splits.
_ABBREV_RE = re.compile(
    r"\b(Dr|Mr|Mrs|Ms|Prof|vs|[Ee]\.g|[Ii]\.e)\."
    r"(?!\s+(?i:if|when|whenever|unless|otherwise|else|only|except|do|don[^\w\s]t|"
    r"never|please|avoid|refrain|under|without)\b)")
_DOT = "\u0001"  # placeholder standing in for a protected period


def _is_street(text: str, start: int) -> bool:
    # "12 Main Dr." / "Ocean Dr.": a capitalised or numeric word that is not the
    # first word of its sentence precedes "Dr." -> a street, which can END a
    # sentence. "Email Dr. Rao" / "never email Dr. Rao" are titles.
    before = text[:start].rstrip()
    words = before.split()
    if not words or not (words[-1][0].isupper() or words[-1][0].isdigit()):
        return False
    head = before[: len(before) - len(words[-1])].rstrip()
    return bool(head) and head[-1] not in ".!?;:"


def _protect_abbrevs(text: str) -> str:
    # Replace ONLY the trailing period with a placeholder; keep original casing.
    return _ABBREV_RE.sub(
        lambda m: m.group(0) if m.group(1) == "Dr" and _is_street(text, m.start())
        else m.group(1) + _DOT, text)


def _restore(text: str) -> str:
    return text.replace(_DOT, ".")


def extract_explicit_constraints(*prompts: str) -> tuple[str, ...]:
    """Robust drop-in replacement for the shipped helper."""
    constraints: list[str] = []
    for prompt in prompts:
        protected = _protect_abbrevs(prompt or "")
        for raw in re.split(r"(?<=[.!?;])\s+|\n+", protected):
            sentence = _restore(raw).strip()             # stored verbatim
            lowered = sentence.translate(_APOS).lower()  # folded for matching only
            masked = _IDIOM_RE.sub(" ", lowered)
            if not (_MARKER_RE.search(masked) or _AVOID_RE.search(masked)):
                continue
            # exclude genuine conditionals, but not concessive "even if/when"
            # or quoted mentions ('"what if" questions')
            stripped = _CONCESSIVE_RE.sub(" ", _QUOTED_RE.sub(" ", lowered))
            if _COND_RE.search(stripped):
                continue
            constraints.append(sentence[: 8 * 1024])
    return tuple(dict.fromkeys(item for item in constraints if item))[:100]
