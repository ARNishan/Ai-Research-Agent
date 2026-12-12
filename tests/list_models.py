# tests/list_models.py
from openai import OpenAI
from config import GEMINI_API_KEY

client = OpenAI(
    api_key=GEMINI_API_KEY,
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
)

for m in client.models.list():
    print(m.id)