import unittest
from unittest.mock import patch

from ddgs.exceptions import DDGSException, RatelimitException, TimeoutException

from daix_code_agent.tools.websearch import websearch


@patch("daix_code_agent.tools.websearch.DDGS")
class WebsearchTests(unittest.TestCase):
    def test_search(self, client):
        client.return_value.text.return_value = [
            {"title": "文档", "href": "https://example.org/", "body": "摘要"}
        ]
        self.assertEqual(websearch.invoke({"query": "  文档 "}), [
            {"title": "文档", "url": "https://example.org/", "snippet": "摘要"}
        ])
        client.assert_called_once_with(timeout=10)
        client.return_value.text.assert_called_once_with("文档", max_results=5)

    def test_blank_query(self, client):
        self.assertIn("关键词", websearch.invoke({"query": "  "}))
        client.assert_not_called()

    def test_no_results(self, client):
        client.return_value.text.side_effect = [[], DDGSException("No results found.")]
        for _ in range(2):
            self.assertEqual(websearch.invoke({"query": "test"}), [])

    def test_search_errors(self, client):
        for error, message in [
            (TimeoutException(), "超时"),
            (RatelimitException(), "限流"),
            (DDGSException("connection failed"), "失败"),
        ]:
            with self.subTest(error=type(error).__name__):
                client.return_value.text.side_effect = error
                result = websearch.invoke({
                    "type": "tool_call", "id": "search", "name": "websearch",
                    "args": {"query": "test"},
                })
                self.assertEqual(result.status, "error")
                self.assertIn(message, result.content)
