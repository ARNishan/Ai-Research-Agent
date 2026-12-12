import importlib.metadata as md

for pkg in ("ddgs", "duckduckgo_search", "smolagents"):
    try:
        print(pkg, md.version(pkg))
    except md.PackageNotFoundError:
        print(pkg, "not installed")

try:
    from ddgs import DDGS
    print("using: ddgs")
except ImportError:
    from duckduckgo_search import DDGS
    print("using: duckduckgo_search")

QUERY = "python latest stable release"

for backend in ["auto", "duckduckgo", "bing", "brave", "google", "mojeek", "yahoo"]:
    print("\n=== backend:", backend)
    try:
        try:
            client = DDGS(timeout=15)
        except TypeError:
            client = DDGS()
        res = client.text(QUERY, max_results=3, backend=backend)
    except Exception as e:
        print("ERROR:", type(e).__name__, str(e)[:200])
        continue
    print("count:", len(res))
    for r in res[:2]:
        print("  keys :", list(r.keys()))
        print("  href :", str(r.get("href"))[:120])
        print("  title:", str(r.get("title"))[:60])