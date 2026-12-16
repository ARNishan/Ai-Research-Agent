import httpx
import openai
import unittest
from unittest.mock import patch

from smolagents import OpenAIModel
from smolagents.models import ChatMessage

from agent.factory import RetryingOpenAIModel


def msg(content):
    return ChatMessage(role="assistant", content=content)


class RetryTests(unittest.TestCase):
    @staticmethod
    def server_error():
        req = httpx.Request("POST", "http://localhost/")
        resp = httpx.Response(503, request=req)
        return openai.InternalServerError("unavailable", response=resp, body=None)

    def test_recovers_from_503(self):
        m = self.make_model()
        m.TRANSIENT_DELAYS = (0, 0)
        with patch.object(
            OpenAIModel, "generate", side_effect=[self.server_error(), msg("ok")]
        ) as g:
            out = m.generate([])
        self.assertEqual(out.content, "ok")
        self.assertEqual(g.call_count, 2)

    def test_raises_after_persistent_503(self):
        m = self.make_model()
        m.TRANSIENT_DELAYS = (0, 0)
        with patch.object(
            OpenAIModel, "generate", side_effect=[self.server_error()] * 3
        ) as g:
            with self.assertRaises(openai.InternalServerError):
                m.generate([])
        self.assertEqual(g.call_count, 3)
    def make_model(self):
        m = RetryingOpenAIModel(
            model_id="x", api_base="http://localhost:1/", api_key="dummy"
        )
        m.RETRY_DELAY = 0
        return m

    def test_retries_then_succeeds(self):
        with patch.object(
            OpenAIModel, "generate", side_effect=[msg(None), msg(""), msg("ok")]
        ) as g:
            out = self.make_model().generate([])
        self.assertEqual(out.content, "ok")
        self.assertEqual(g.call_count, 3)

    
    def test_gives_up_after_retries(self):
        with patch.object(
            OpenAIModel,
            "generate",
            side_effect=[msg(None)] * 4
        ) as g:
            out = self.make_model().generate([])

        self.assertIsNone(out.content)
        self.assertEqual(g.call_count, 4)


    def test_no_retry_when_content_present(self):
        with patch.object(OpenAIModel, "generate", side_effect=[msg("hi")]) as g:
            out = self.make_model().generate([])
        self.assertEqual(out.content, "hi")
        self.assertEqual(g.call_count, 1)


if __name__ == "__main__":
    unittest.main()