# tests/test_checks.py
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from agent.checks import research_report_check

GOOD = """## Answer
Python 3.15.3 is the latest [1].

## Retrieved facts
- Latest is 3.15.3 [1].

## Source comparison
Only one source was used.

## Assumptions / not verified
None

## Sources
[1] https://www.python.org/downloads/
"""


def memory(obs=""):
    return SimpleNamespace(steps=[SimpleNamespace(observations=obs)])


AGENT = SimpleNamespace(web_calls_at_start=0)
SEEN = "URL: https://www.python.org/downloads/"


class CheckTests(unittest.TestCase):
    def run_check(self, answer, obs=SEEN, web_calls=5):
        with patch("agent.checks.web_call_count", return_value=web_calls):
            return research_report_check(answer, memory(obs), agent=AGENT)

    def test_non_web_run_is_not_enforced(self):
        self.assertTrue(self.run_check("Result: 12600", web_calls=0))

    def test_good_report_passes(self):
        self.assertTrue(self.run_check(GOOD))

    def test_missing_sections_rejected(self):
        with self.assertRaises(AssertionError) as c:
            self.run_check("Python 3.15 is not released yet.")
        self.assertIn("missing sections", str(c.exception))

    def test_unseen_source_rejected(self):
        with self.assertRaises(AssertionError) as c:
            self.run_check(GOOD, obs="nothing relevant")
        self.assertIn("never appeared", str(c.exception))

    def test_marker_without_source_rejected(self):
        bad = GOOD.replace("[1] https://www.python.org/downloads/", "[2] https://www.python.org/downloads/")
        with self.assertRaises(AssertionError):
            self.run_check(bad)

    def test_could_not_verify_allowed(self):
        honest = (
            "## Answer\nI could not verify this.\n\n## Retrieved facts\nNone\n\n"
            "## Source comparison\nNo sources.\n\n"
            "## Assumptions / not verified\nEverything.\n\n## Sources\nNone\n"
        )
        self.assertTrue(self.run_check(honest))


if __name__ == "__main__":
    unittest.main()