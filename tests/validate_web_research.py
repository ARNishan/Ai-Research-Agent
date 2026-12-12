import re
from urllib.parse import urljoin

from agent.factory import create_agent
from smolagents.memory import ActionStep

TASK = (
    "What is the latest stable release version of Python? "
    "Search the web, visit at least one source page, and answer with sources."
)

URL_RE = re.compile(r"https?://[^\s)\]>'\"]+")
VISIT_RE = re.compile(r"""visit_webpage\(\s*(?:url\s*=\s*)?["']([^"']+)["']""")
REL_RE = re.compile(r"""\]\((/[^)\s"]*)""")


def norm(url):
    return url.rstrip(".,;:").rstrip("/")


def main():
    agent = create_agent()
    final = str(agent.run(TASK, reset=True))

    print("\n" + "=" * 60)
    print("FINAL ANSWER:\n", final)
    print("=" * 60)

    steps = [s for s in agent.memory.steps if isinstance(s, ActionStep)]
    code = "\n".join((getattr(s, "code_action", None) or "") for s in steps)
    obs = "\n".join((s.observations or "") for s in steps)
    outputs = [(getattr(s, "model_output", None) or "") for s in steps]

    # URLs the agent genuinely retrieved:
    # 1) absolute URLs in tool output
    # 2) pages it successfully visited (URL passed to visit_webpage)
    # 3) relative links on visited pages, resolved against the visited URL
    visited = set()
    for s in steps:
        if s.error is None:
            visited |= {norm(u) for u in VISIT_RE.findall(getattr(s, "code_action", None) or "")}

    retrieved = {norm(u) for u in URL_RE.findall(obs)} | visited
    for base in visited:
        for rel in REL_RE.findall(obs):
            retrieved.add(norm(urljoin(base + "/", rel)))

    final_urls = {norm(u) for u in URL_RE.findall(final)}
    invented = {u for u in final_urls if u not in retrieved}

    error_steps = [
        (s.step_number, str(s.error)[:300]) for s in steps if s.error is not None
    ]

    # Task-specific grounding: every version number in the final answer
    # must appear in the tool output.
    ver_re = re.compile(r"\b\d+\.\d+\.\d+\b")
    final_versions = set(ver_re.findall(final))
    obs_versions = set(ver_re.findall(obs))

    checks = {
        "web_search was called": "web_search(" in code,
        "visit_webpage was called": "visit_webpage(" in code,
        "Final answer contains URL(s)": bool(final_urls),
        "All cited URLs were actually retrieved": bool(final_urls) and not invented,
        "Versions in final answer appear in tool output": (
            bool(final_versions) and final_versions <= obs_versions
        ),
        "No fabricated observations in LLM output": not any(
            "Execution logs:" in o for o in outputs
        ),
        "Finished within max_steps": len(steps) <= agent.max_steps,
    }

    print(f"Steps used: {len(steps)} (max_steps={agent.max_steps})")
    for name, ok in checks.items():
        print(("PASS" if ok else "FAIL"), "-", name)
    print(f"INFO - Steps with errors (recovered or not): {len(error_steps)}")
    for num, err in error_steps:
        print(f"   step {num}: {err}")
    if invented:
        print("Cited but never retrieved:", invented)


if __name__ == "__main__":
    main()