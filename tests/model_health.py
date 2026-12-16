import time

from openai import OpenAI

from config import GEMINI_API_KEY

CANDIDATES = [
    "gemini-3.8-flash",
    "gemini-3.7-flash",
    "gemini-3.5-flash",
    "gemini-2.5-flash",
    "gemini-flash-latest",
    "gemini-3.1-flash-lite",
]

client = OpenAI(
    api_key=GEMINI_API_KEY,
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
    timeout=60,
    max_retries=0,  # no hidden retries: we want the raw status
)

for model in CANDIDATES:
    start = time.time()
    try:
        r = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": "Reply with exactly: OK"}],
            max_tokens=256,
        )
        ch = r.choices[0]
        print(f"{model:24} OK  {time.time() - start:5.1f}s "
              f"content={ch.message.content!r} finish={ch.finish_reason}")
    except Exception as e:
        print(f"{model:24} ERR {time.time() - start:5.1f}s "
              f"{type(e).__name__}: {str(e)[:80]}")