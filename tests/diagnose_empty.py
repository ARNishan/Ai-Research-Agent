# tests/diagnose_empty.py
import time

from openai import OpenAI

from agent.factory import create_agent
from config import GEMINI_API_KEY, GEMINI_MODEL

TASK = (
    "What are the main differences between Python 3.14 and Python 3.15? "
    "Use at least two different sources and compare them."
)

agent = create_agent()
system = getattr(agent, "system_prompt", None)
if system is None:
    system = agent.memory.system_prompt.system_prompt
print("model:", GEMINI_MODEL, "| system prompt chars:", len(system))

client = OpenAI(
    api_key=GEMINI_API_KEY,
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
    timeout=120,
    max_retries=0,
)
messages = [
    {"role": "system", "content": system},
    {"role": "user", "content": f"New task:\n{TASK}"},
]


def trial(label, **extra):
    start = time.time()
    try:
        r = client.chat.completions.create(
            model=GEMINI_MODEL, messages=messages, max_tokens=4096, **extra
        )
    except Exception as e:
        print(f"[{label}] ERR {time.time() - start:.1f}s {type(e).__name__}: {str(e)[:100]}")
        return
    ch = r.choices[0]
    text = ch.message.content or ""
    print(f"[{label}] {time.time() - start:.1f}s finish={ch.finish_reason} chars={len(text)} usage={r.usage}")
    print("    head:", repr(text[:100]))


for i in range(3):
    trial(f"plain#{i + 1}")
for i in range(3):
    trial(f"stop#{i + 1}", stop=["Observation:", "Calling tools:"])