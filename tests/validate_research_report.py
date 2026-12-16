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

from tools.web_search import PAGE_CACHE

PEP_RE = re.compile(r"\bPEP\s*(\d+)", re.IGNORECASE)
CODE_RE = re.compile(r"`([^`]{3,40})`")


def facts_bullets(text):
    m = re.search(r"##\s*Retrieved facts\s*(.*?)(?=\n##\s|\Z)", text, re.IGNORECASE | re.DOTALL)
    if not m:
        return []
    return [l.strip() for l in m.group(1).splitlines() if l.strip().startswith(("-", "*"))]


def anchor_in(anchor, text):
    if anchor.isdigit():
        return re.search(rf"pep[\s\-]*0*{anchor}\b", text, re.IGNORECASE) is not None
    return anchor.lower() in text.lower()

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

def dump_pages():
    import pathlib

    out = pathlib.Path("debug_pages")
    out.mkdir(exist_ok=True)
    for i, (u, t) in enumerate(PAGE_CACHE.items(), 1):
        (out / f"page_{i}.txt").write_text(f"URL: {u}\n\n{t}", encoding="utf-8")
    print("Dumped pages to debug_pages/")

def main():
    task = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_TASK
    PAGE_CACHE.clear()
    agent = create_agent()
    try:
        final = str(agent.run(task, reset=True))
    except Exception as e:
        print(f"\nRUN ABORTED: {type(e).__name__}: {str(e)[:200]}")
        print("API/runtime failure, NOT a validation result. Re-run later.")
        dump_pages()
        return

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

    visited |= set(PAGE_CACHE)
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
    domains = {urlparse(u).netloc for u in PAGE_CACHE}
    low = final.lower()

    seen_urls = set()
    guessed = []
    for s in steps:
        for u in VISIT_RE.findall(getattr(s, "code_action", None) or ""):
            if norm(u) not in seen_urls:
                guessed.append(u)
        seen_urls |= {norm(u) for u in URL_RE.findall(s.observations or "")}
        
    if guessed:
        print("Visited URLs never seen in earlier output:", guessed)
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
        "Agent ended via final_answer (not max-steps fallback)": not any(
            "Reached max steps" in str(s.error) for s in steps
        ),
        "Visited URLs appeared in earlier tool output (not guessed)": not guessed,
    }

    advisory = []
    for bullet in facts_bullets(final):
        anchors = set(PEP_RE.findall(bullet)) | {c.strip("()") for c in CODE_RE.findall(bullet)}
        if not anchors:
            continue
        for mk in sorted(set(re.findall(r"\[(\d+)\]", bullet))):
            text = " ".join(PAGE_CACHE.get(u, "") for u in (defined.get(mk) or set()))
            if not any(anchor_in(a, text) for a in anchors):
                advisory.append((mk, sorted(anchors), bullet[:70]))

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

    if not facts_bullets(final):
        print("ADVISORY - skipped: no 'Retrieved facts' bullets found (0 here is NOT a pass)")
    else:
        print(f"ADVISORY - citation support (heuristic, not PASS/FAIL): {len(advisory)} suspicious")
        for mk, anchors, snippet in advisory:
            print(f"   [{mk}] anchors {anchors} not in cached text of source {mk}: {snippet}...")

    print("Pages fetched:", sorted(PAGE_CACHE))
    print("\nSTEP TRACE")
    for s in steps:
        code_s = getattr(s, "code_action", None) or ""
        used = [t for t in ("web_search", "visit_webpage", "final_answer") if f"{t}(" in code_s]
        obs_s = (s.observations or "").replace("\n", " ")[:90]
        print(f"  step {s.step_number}: {'ERR' if s.error else 'ok '} tools={used} obs='{obs_s}'")

    dump_pages()


if __name__ == "__main__":
    main()