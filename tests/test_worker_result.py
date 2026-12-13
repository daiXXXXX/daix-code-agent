import asyncio
import unittest
from temporalio.converter import DataConverter
from unittest.mock import AsyncMock, patch

from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
from langchain_core.messages import AIMessage

from daix_code_agent.worker.worker import Agent_Workflow, RunResult, run_activity


class TestModel(FakeMessagesListChatModel):
    def bind_tools(self, tools, **kwargs):
        return self


class WorkerResultTests(unittest.TestCase):
    def test_history_precedes_current_prompt(self):
        history = [{"role": "user", "content": "项目代号是青竹"},
                   {"role": "assistant", "content": "记住了"}]
        with patch("daix_code_agent.worker.worker.New_Agent") as create:
            run_activity({"prompt": "代号是什么？", "history": history})
        messages = create.return_value.stream.call_args.args[0]["messages"]
        self.assertEqual(messages, [*history, {"role": "user", "content": "代号是什么？"}])

    def test_workflow_returns_result_with_and_without_tool_calls(self):
        async def execute_activity(_, request, *, result_type, **kwargs):
            converter = DataConverter.default
            payloads = await converter.encode([run_activity(request)])
            return (await converter.decode(payloads, [result_type]))[0]

        responses = [
            AIMessage(content="", tool_calls=[
                {"id": str(i), "name": "websearch", "args": {"query": "test"}}
            ])
            for i in range(2)
        ] + [AIMessage(content="完成"), AIMessage(content="无需搜索")]
        with (
            patch.dict("os.environ", OPENAI_API_KEY="test", OPENAI_BASE_URL="test"),
            patch("langchain_openai.ChatOpenAI", return_value=TestModel(responses=responses)),
            patch("daix_code_agent.tools.websearch.DDGS") as search,
            patch("daix_code_agent.worker.chunks.post_chunk") as callback,
            patch("daix_code_agent.worker.worker.workflow.execute_activity",
                  new_callable=AsyncMock, side_effect=execute_activity),
        ):
            search.return_value.text.return_value = []
            first = asyncio.run(Agent_Workflow().run({"prompt": "搜索"}))
            second = asyncio.run(Agent_Workflow().run({"prompt": "你好"}))

        self.assertEqual(first, RunResult("完成", ["websearch", "websearch"]))
        self.assertEqual(second, RunResult("无需搜索", []))
        self.assertEqual(search.return_value.text.call_count, 2)
        self.assertEqual([call.args for call in callback.call_args_list],
                         [(1, "完成"), (1, "无需搜索")])
