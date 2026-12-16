"""final_answer_checks: enforce the research-report contract in code."""
import re

from tools.web_search import norm_url, web_call_count

URL_RE = re.compile(r"https?://[^\s)\]>'\"]+")
SECTIONS = ("answer", "retrieved facts", "source comparison", "assumptions", "sources")
SOURCES_HEADER_RE = re.compile(r"^\s*#{1,6}\s*Sources\s*$", re.IGNORECASE | re.MULTILINE)
SOURCE_LINE_RE = re.compile(r"^\s*[-*]?\s*\[(\d+)\]")

TEMPLATE = (
    "## Answer, ## Retrieved facts, ## Source comparison, "
    "## Assumptions / not verified, ## Sources"
)


def _split_sources(text):
    m = SOURCES_HEADER_RE.search(text)
    if not m:
        return text, ""
    return text[: m.start()], text[m.end():]


def research_report_check(final_answer, memory, agent=None):
    """Only enforced when this run made web_search / visit_webpage calls."""
    started = getattr(agent, "web_calls_at_start", 0)
    if web_call_count() <= started:
        return True  # not a web research run (calculator, time, ...)

    text = str(final_answer)
    low = text.lower()

    missing = [
        s for s in SECTIONS
        if not re.search(rf"^\s*#{{2,6}}\s*{re.escape(s)}", low, re.MULTILINE)
    ]
    assert not missing, (
        f"Final answer is missing sections: {missing}. "
        f"Rewrite it with exactly these sections: {TEMPLATE}."
    )

    body, sources_text = _split_sources(text)
    defined = {}
    for line in sources_text.splitlines():
        m = SOURCE_LINE_RE.match(line)
        if m:
            defined[m.group(1)] = {norm_url(u) for u in URL_RE.findall(line)}
    markers = set(re.findall(r"\[(\d+)\]", body))

    if not markers and not defined:
        assert "could not verify" in low, (
            "The answer has no citations. Cite sources like [1] and list them under "
            "## Sources, or state 'I could not verify this' if you found no evidence."
        )
        return True

    assert markers <= set(defined), (
        f"Citation markers without a Sources entry: {sorted(markers - set(defined))}."
    )
    assert all(defined.values()), "Every Sources entry must contain a full URL."

    obs = "\n".join(
        (getattr(s, "observations", None) or "") for s in getattr(memory, "steps", [])
    )
    seen = {norm_url(u) for u in URL_RE.findall(obs)}
    unseen = sorted(u for urls in defined.values() for u in urls if u not in seen)
    assert not unseen, (
        f"These Sources URLs never appeared in tool output of earlier steps: {unseen}. "
        "Cite only URLs you actually saw. Do not search and answer in the same step; "
        "wait for the tool output first."
    )
    return True