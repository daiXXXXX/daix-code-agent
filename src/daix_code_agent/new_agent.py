def New_Agent(tools, *, tools_called: list[str] | None = None):
    import os

    from langchain.agents import create_agent
    from langchain.agents.middleware import ModelCallLimitMiddleware, wrap_tool_call
    from langchain_openai import ChatOpenAI

    @wrap_tool_call
    def log_tool_call(request, handler):
        name = request.tool_call["name"]
        print(f"调用工具：{name}", flush=True)
        if tools_called is not None and request.tool is not None:
            tools_called.append(name)
        return handler(request)

    client = ChatOpenAI(
        streaming=True,
        model=os.getenv("OPENAI_MODEL", "qwen3.5-flash"),
        api_key=os.environ["OPENAI_API_KEY"],
        base_url=os.environ["OPENAI_BASE_URL"],
        use_responses_api=False,
    )

    agent = create_agent(
        model=client,
        tools=tools,
        system_prompt=(
            "你是一个 Code Agent，通过工具完成用户任务。"
            "先查看相关文件，再修改代码；修改后运行验证。"
            "根据工具实际返回结果判断是否完成，用中文回答。"
        ),
        middleware=[
            log_tool_call,
            ModelCallLimitMiddleware(
                run_limit=10,
                exit_behavior="end"
            )
        ]
    )

    return agent
