import sys
import time
import openai
from tools.document_reader import DOCUMENT_INSTRUCTIONS, build_document_tools
from tools.document_processing import build_document_processing_tools
from smolagents import CodeAgent, OpenAIModel
from config import GEMINI_API_KEY, GEMINI_MODEL
from tools.calculator import engineering_calculator
from tools.datetime_tool import get_current_time
from agent.checks import research_report_check
from tools.web_search import (
    FALLBACK_ANSWER_PROMPT,
    RESEARCH_INSTRUCTIONS,
    build_web_tools,
    web_call_count,
)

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


class RetryingOpenAIModel(OpenAIModel):
    """OpenAIModel with two extra safeguards:

    1. Retries when the API returns an empty message (content=None).
    2. Retries transient server errors (503, 429, connection problems)
       with a longer backoff, instead of crashing the whole agent run.
    """

    EMPTY_RETRIES = 3
    RETRY_DELAY = 2.0
    TRANSIENT_DELAYS = (10, 30, 60)  # seconds between attempts
    TRANSIENT_ERRORS = (
        openai.InternalServerError,
        openai.RateLimitError,
        openai.APIConnectionError,
    )

    @staticmethod
    def _is_empty(msg):
        content = getattr(msg, "content", None)
        no_text = content is None or (isinstance(content, str) and not content.strip())
        return no_text and not getattr(msg, "tool_calls", None)

    @staticmethod
    def _describe(msg):
        try:
            raw = getattr(msg, "raw", None)
            reason = raw.choices[0].finish_reason
            return f"finish_reason={reason}, usage={getattr(raw, 'usage', None)}"
        except Exception:
            return "no diagnostics available"

    def _generate_with_backoff(self, *args, **kwargs):
        delays = self.TRANSIENT_DELAYS
        for attempt in range(len(delays) + 1):
            try:
                return super().generate(*args, **kwargs)
            except self.TRANSIENT_ERRORS as e:
                if attempt == len(delays):
                    raise
                wait = delays[attempt]
                print(
                    f"[model] transient API error ({type(e).__name__}); "
                    f"waiting {wait}s, retry {attempt + 1}/{len(delays)}",
                    file=sys.stderr,
                )
                time.sleep(wait)

    def generate(self, *args, **kwargs):
        msg = self._generate_with_backoff(*args, **kwargs)
        for attempt in range(1, self.EMPTY_RETRIES + 1):
            if not self._is_empty(msg):
                break
            print(
                f"[model] empty response ({self._describe(msg)}); "
                f"retry {attempt}/{self.EMPTY_RETRIES}",
                file=sys.stderr,
            )
            time.sleep(self.RETRY_DELAY)
            msg = self._generate_with_backoff(*args, **kwargs)
        return msg

def create_model():
    return RetryingOpenAIModel(
        model_id=GEMINI_MODEL,
        api_base=(
            "https://generativelanguage.googleapis.com/"
            "v1beta/openai/"
        ),
        api_key=GEMINI_API_KEY,
        max_tokens=4096,
    )

class ResearchCodeAgent(CodeAgent):
    """CodeAgent that records how many web calls existed when a run started,
    so final_answer_checks can tell whether this run was web research."""

    def run(self, *args, **kwargs):
        self.web_calls_at_start = web_call_count()
        return super().run(*args, **kwargs)

def create_agent():
    configure_console()
    agent = ResearchCodeAgent(
        model=create_model(),
        tools=[
            engineering_calculator,
            get_current_time,
            *build_web_tools(),
            *build_document_tools(),
            *build_document_processing_tools(),
        ],
        max_steps=10,
        verbosity_level=2,
        code_block_tags="markdown",
        instructions=f"{BASE_INSTRUCTIONS}\n\n{RESEARCH_INSTRUCTIONS}\n\n{DOCUMENT_INSTRUCTIONS}",
        final_answer_checks=[research_report_check],
    )
    agent.prompt_templates["final_answer"]["post_messages"] = FALLBACK_ANSWER_PROMPT
    return agent