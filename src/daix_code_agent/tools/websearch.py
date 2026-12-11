from ddgs import DDGS
from ddgs.exceptions import DDGSException, RatelimitException, TimeoutException
from langchain.tools import tool
from langchain_core.tools import ToolException


@tool
def websearch(query: str) -> list[dict[str, str]]:
    """按关键词搜索网页，返回标题、链接和摘要。"""
    query = query.strip()
    if not query:
        raise ToolException("请输入网页搜索关键词。")

    try:
        results = DDGS(timeout=10).text(query, max_results=5)
    except TimeoutException as exc:
        raise ToolException("网页搜索超时。") from exc
    except RatelimitException as exc:
        raise ToolException("网页搜索受到限流。") from exc
    except DDGSException as exc:
        if str(exc) == "No results found.":
            return []
        raise ToolException("网页搜索失败。") from exc

    return [
        {"title": row["title"], "url": row["href"], "snippet": row["body"]}
        for row in results
    ]

# 失败传回 agent 处理
websearch.handle_tool_error = True
