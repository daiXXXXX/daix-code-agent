import asyncio
from concurrent.futures.thread import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any, NotRequired, TypedDict

from temporalio import workflow, activity
from temporalio.client import Client
from temporalio.worker import Worker

from daix_code_agent.new_agent import New_Agent


class RunRequest(TypedDict):
    prompt: str
    history: NotRequired[list[dict[str, str]]]


@dataclass
class RunResult:
    result: str
    tools_called: list[str] = field(default_factory=list)


@activity.defn
def run_activity(request: RunRequest) -> RunResult:
    from langchain_core.messages import AIMessage

    from daix_code_agent.worker.chunks import post_chunk
    from daix_code_agent.tools.run_command import run_command
    from daix_code_agent.tools.search_files import search_files
    from daix_code_agent.tools.websearch import websearch

    tools_called: list[str] = []
    agent = New_Agent([websearch, run_command, search_files], tools_called=tools_called)

    stream = agent.stream(
        {"messages": [*request.get("history", []), {"role": "user", "content": request["prompt"]}]},
        config={"max_concurrency": 2, "recursion_limit": 100},
        stream_mode=["messages", "values"],
        version="v2",
    )

    seq = 0
    final_text = ""
    for event in stream:
        if event["type"] == "values":
            final_text = event["data"]["messages"][-1].text
            continue

        message, _ = event["data"]
        if not isinstance(message, AIMessage) or not message.text:
            continue

        seq += 1
        text = str(message.text)
        print(f"[chunk {seq}] {text}", flush=True)
        post_chunk(seq, text)

    return RunResult(result=final_text, tools_called=tools_called)


@workflow.defn
class Agent_Workflow:
    @workflow.run
    async def run(self, request: RunRequest) -> RunResult:
        # Older executions recorded LangChain messages as the Activity result.
        result = await workflow.execute_activity(
            "run_activity",
            request,
            result_type=dict[str, Any],
            start_to_close_timeout=timedelta(minutes=2),
        )
        if "result" not in result:
            content = result["messages"][-1]["content"]
            result["result"] = content if isinstance(content, str) else "".join(
                block if isinstance(block, str) else block["text"]
                for block in content if isinstance(block, str) or block.get("type") == "text"
            )
        return RunResult(result=result["result"], tools_called=result.get("tools_called", []))


async def main() -> None:
    client = await Client.connect("http://localhost:7233", namespace='default')

    with ThreadPoolExecutor(max_workers=4) as executor:
        worker = Worker(
            client,
            task_queue='daix-agent',
            activity_executor=executor,
            workflows=[Agent_Workflow],
            activities=[run_activity],
            max_concurrent_activities=4
        )
        await  worker.run()

def start() -> None:
    from dotenv import load_dotenv

    load_dotenv()
    asyncio.run(main())


if __name__ == "__main__":
    start()
