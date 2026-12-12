# tests/ping_model.py
import time
from openai import OpenAI
from config import GEMINI_API_KEY, GEMINI_MODEL

client = OpenAI(
    api_key=GEMINI_API_KEY,
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
    timeout=60,
)

start = time.time()
resp = client.chat.completions.create(
    model=GEMINI_MODEL,
    messages=[{"role": "user", "content": "Reply with exactly: OK"}],
    max_tokens=20,
)
print("Response:", resp.choices[0].message.content)
print(f"Latency : {time.time() - start:.1f}s")