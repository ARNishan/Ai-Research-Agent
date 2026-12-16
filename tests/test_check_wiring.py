# tests/test_check_wiring.py
"""Verifies research_report_check is wired into the real agent (no model call)."""
import unittest

import tools.web_search as ws
from agent.factory import create_agent
from smolagents.utils import AgentError


class WiringTests(unittest.TestCase):
    def test_bad_answer_rejected_on_web_runs(self):
        agent = create_agent()
        agent.web_calls_at_start = ws.web_call_count()
        ws._WEB_CALLS += 1  # simulate one web call during this run
        with self.assertRaises(AgentError) as ctx:
            agent._validate_final_answer("Python 3.15 is not released yet.")
        self.assertIn("missing sections", str(ctx.exception))

    def test_non_web_run_not_enforced(self):
        agent = create_agent()
        agent.web_calls_at_start = ws.web_call_count()
        agent._validate_final_answer("Result: 12600")  # must not raise