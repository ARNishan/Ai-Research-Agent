"""Phase 3 validation: multi-source report structure and citation integrity.

Usage:
    python -m tests.validate_research_report
    python -m tests.validate_research_report "your own research question"
"""
import re
import sys
from urllib.parse import urljoin, urlparse

from agent.factory import create_agent
from smolagents.memory import ActionStep

DEFAULT_TASK = (
    "What are the main differences between Python 3.14 and Python 3.15? "
    "Use at least two different sources and compare them."
)

URL_RE = re.compile(r"https?://[^\s)\]>'\"]+")
VISIT_RE = re.compile(r"""visit_webpage\(\s*(?:url\s*=\s*)?["']([^"']+)["']""")
REL_RE = re.compile(r"""\]\((/[^)\s"]*)""")
SOURCE_LINE_RE = re.compile(r"^\s*[-*]?\s*\[(\d+)\]")


def norm(url):
    return url.rstrip(".,;:").rstrip("/")


def split_sources(text):
    """Return (body, sources_section). Sources header may be '## Sources'."""
    m = re.search(r"^\s*#{1,6}\s*Sources\s*$", text, re.IGNORECASE | re.MULTILINE)
    if not m:
        return text, ""
    return text[: m.start()], text[m.end():]


def main():
    task = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_TASK
    agent = create_agent()
    final = str(agent.run(task, reset=True))

    print("\n" + "=" * 60)
    print("FINAL ANSWER:\n", final)
    print("=" * 60)

    steps = [s for s in agent.memory.steps if isinstance(s, ActionStep)]
    obs = "\n".join((s.observations or "") for s in steps)
    outputs = [(getattr(s, "model_output", None) or "") for s in steps]

    visited = set()
    for s in steps:
        if s.error is None:
            visited |= {norm(u) for u in VISIT_RE.findall(getattr(s, "code_action", None) or "")}

    retrieved = {norm(u) for u in URL_RE.findall(obs)} | visited
    for base in visited:
        for rel in REL_RE.findall(obs):
            retrieved.add(norm(urljoin(base + "/", rel)))

    body, sources_text = split_sources(final)
    defined = {}  # marker number -> set of urls
    for line in sources_text.splitlines():
        m = SOURCE_LINE_RE.match(line)
        if m:
            defined[m.group(1)] = {norm(u) for u in URL_RE.findall(line)}

    used_markers = set(re.findall(r"\[(\d+)\]", body))
    source_urls = set().union(*defined.values()) if defined else set()
    unretrieved = {u for u in source_urls if u not in retrieved}
    domains = {urlparse(u).netloc for u in visited}
    low = final.lower()

    checks = {
        "Required sections present": all(
            h in low for h in ("retrieved facts", "source comparison", "assumptions", "sources")
        ),
        "Body contains citation markers": bool(used_markers),
        "Every marker has a Sources entry": bool(used_markers) and used_markers <= set(defined),
        "Every Sources entry has a URL": bool(defined) and all(defined.values()),
        "All Sources URLs were actually retrieved": bool(source_urls) and not unretrieved,
        "Visited pages from >= 2 domains": len(domains) >= 2,
        "No fabricated observations in LLM output": not any(
            "Execution logs:" in o for o in outputs
        ),
        "Finished within max_steps": len(steps) <= agent.max_steps,
    }

    error_steps = [(s.step_number, str(s.error)[:300]) for s in steps if s.error is not None]

    print(f"Steps used: {len(steps)} (max_steps={agent.max_steps})")
    print("Domains visited:", sorted(domains))
    for name, ok in checks.items():
        print(("PASS" if ok else "FAIL"), "-", name)
    print(f"INFO - Steps with errors (recovered or not): {len(error_steps)}")
    for num, err in error_steps:
        print(f"   step {num}: {err}")
    if unretrieved:
        print("Sources never retrieved:", unretrieved)
    unused = set(defined) - used_markers
    if unused:
        print("INFO - Sources listed but never cited in body:", sorted(unused))


if __name__ == "__main__":
    main()