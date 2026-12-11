import asyncio
from concurrent.futures.thread import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any

from temporalio import workflow, activity
from temporalio.client import Client
from temporalio.worker import Worker

from daix_code_agent.new_agent import New_Agent


@dataclass
class RunResult:
    result: str
    tools_called: list[str] = field(default_factory=list)


@activity.defn
def run_activity(request: dict[str, str]) -> RunResult:
    from daix_code_agent.tools.run_command import run_command
    from daix_code_agent.tools.search_files import search_files
    from daix_code_agent.tools.websearch import websearch

    tools_called: list[str] = []
    agent = New_Agent([websearch, run_command, search_files], tools_called=tools_called)

    result = agent.invoke(
        {"messages": [{"role": "user", "content": request["prompt"]}]},
        config={"max_concurrency": 1, "recursion_limit": 100},
    )

    return RunResult(result=result["messages"][-1].text, tools_called=tools_called)


@workflow.defn
class Agent_Workflow:
    @workflow.run
    async def run(self, request: dict[str, str]) -> RunResult:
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
