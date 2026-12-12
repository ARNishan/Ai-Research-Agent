import sys

from smolagents import CodeAgent, OpenAIModel
from config import GEMINI_API_KEY, GEMINI_MODEL
from tools.calculator import engineering_calculator
from tools.datetime_tool import get_current_time
from tools.web_search import RESEARCH_INSTRUCTIONS, build_web_tools

BASE_INSTRUCTIONS = """\
You are an AI Research and Engineering Assistant.

General Guidelines:
- Understand the user's request before taking action.
- Use available tools whenever they are needed.
- Never fabricate tool results; use actual tool outputs when preparing answers.
- For multiple tasks, execute the necessary tools and combine their results.
- Present final answers in clear, user-friendly Markdown.
- Do not expose raw Python dictionaries or internal execution details.
"""

def configure_console():
    """Prevent UnicodeEncodeError on Windows consoles (e.g. cp1252).

    Web pages contain characters the console cannot encode. Replace them
    instead of crashing the agent run.
    """
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass


def create_model():
    return OpenAIModel(
        model_id=GEMINI_MODEL,
        api_base=(
            "https://generativelanguage.googleapis.com/"
            "v1beta/openai/"
        ),
        api_key=GEMINI_API_KEY,
        max_tokens=4096,
    )



def create_agent():
    configure_console()
    return CodeAgent(
        model=create_model(),
        tools=[
            engineering_calculator,
            get_current_time,
            *build_web_tools(),
        ],
        max_steps=8,
        verbosity_level=2,
        code_block_tags="markdown",
        instructions=f"{BASE_INSTRUCTIONS}\n\n{RESEARCH_INSTRUCTIONS}",
    )
