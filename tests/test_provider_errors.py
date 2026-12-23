from unittest import TestCase
from unittest.mock import patch

from fastapi.testclient import TestClient
from langchain_google_genai.chat_models import GoogleAPIError

from app.ai.llm import get_llm
from app.db.session import get_db
from app.main import app


def failure(code):
    return GoogleAPIError(code, {"error": {"message": "private provider detail"}})


class ProviderErrorTests(TestCase):
    def setUp(self):
        overrides = {get_llm: object, get_db: object}
        self.enterContext(patch.dict(app.dependency_overrides, overrides))
        self.client = TestClient(app)

    def test_upstream_errors(self):
        for code, expected in [(504, 504), (503, 502)]:
            with (
                self.subTest(code=code),
                patch("app.api.ask.answer", side_effect=failure(code)),
            ):
                response = self.client.post("/ask", json={"question": "test"})
                self.assertEqual(response.status_code, expected)
                self.assertNotIn("private", response.text)

    def test_partial_stream_ends_with_error(self):
        def stream(*args):
            yield "partial"
            raise failure(504)

        with patch("app.api.ask.answer_stream", stream):
            response = self.client.post("/ask/stream", json={"question": "test"})
        self.assertIn("partial", response.text)
        self.assertIn("event: error", response.text)
        self.assertIn("504", response.text)
        self.assertNotIn("private", response.text)
        self.assertNotIn("event: done", response.text)
