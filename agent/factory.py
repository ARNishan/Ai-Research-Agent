
from smolagents import CodeAgent, OpenAIModel

from config import GEMINI_API_KEY, GEMINI_MODEL

from tools.calculator import engineering_calculator
from tools.datetime_tool import get_current_time


def create_agent():

    model = OpenAIModel(
        model_id=GEMINI_MODEL,
        api_base=(
            "https://generativelanguage.googleapis.com/"
            "v1beta/openai/"
        ),
        api_key=GEMINI_API_KEY,
        max_tokens=2048,
    )

    agent = CodeAgent(
        model=model,
        tools=[
            engineering_calculator,
            get_current_time,
        ],
        instructions="""
        You are an AI Research and Engineering Assistant.

        Guidelines:
        - Understand the user's request before taking action.
        - Use available tools whenever they are needed.
        - Never fabricate tool results.
        - Use actual tool outputs when preparing answers.
        - For multiple tasks, execute the necessary tools
        and combine their results.
        - Present final answers in clear, user-friendly Markdown.
        - Do not expose raw Python dictionaries or internal
        execution details.
        """,
        max_steps=3,
        verbosity_level=2,
        code_block_tags="markdown",  # Important for Gemini response formatting
    )

    return agent
