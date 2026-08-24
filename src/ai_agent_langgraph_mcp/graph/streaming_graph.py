"""流式输出 —— 逐 token / 逐节点返回。

学习点（W5）：
- astream_events：细粒度流式（token 级别）
- astream：节点级别流式（每个节点完成后输出状态）
- astream 的 stream_mode：values / updates / messages
- 流式输出是提升用户体验的关键，也是面试常考点
"""

from __future__ import annotations

from typing import AsyncGenerator, TypedDict

from langchain_core.messages import HumanMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from typing_extensions import Annotated

from ai_agent_langgraph_mcp.llm import get_llm


class StreamState(TypedDict):
    messages: Annotated[list, add_messages]


def build_stream_graph():
    """构建支持流式输出的对话图。"""

    def chatbot(state: StreamState) -> dict:
        llm = get_llm()
        response = llm.invoke(state["messages"])
        return {"messages": [response]}

    graph = StateGraph(StreamState)
    graph.add_node("chatbot", chatbot)
    graph.add_edge(START, "chatbot")
    graph.add_edge("chatbot", END)
    return graph.compile(checkpointer=MemorySaver())


_graph = build_stream_graph()


async def stream_tokens(message: str, thread_id: str = "stream") -> AsyncGenerator[str, None]:
    """逐 token 流式输出（最细粒度）。

    使用 astream_events 监听 LLM 的 token 事件。
    """
    config = {"configurable": {"thread_id": thread_id}}
    inputs = {"messages": [HumanMessage(content=message)]}

    async for event in _graph.astream_events(
        inputs, config=config, version="v2"
    ):
        kind = event["event"]
        if kind == "on_chat_model_stream":
            chunk = event["data"]["chunk"]
            if chunk.content:
                yield chunk.content


async def stream_steps(message: str, thread_id: str = "stream") -> AsyncGenerator[dict, None]:
    """逐节点流式输出（节点级别，展示执行进度）。

    使用 astream(stream_mode="updates")，每个节点完成后输出。
    """
    config = {"configurable": {"thread_id": thread_id}}
    inputs = {"messages": [HumanMessage(content=message)]}

    async for chunk in _graph.astream(
        inputs, config=config, stream_mode="updates"
    ):
        for node_name, node_output in chunk.items():
            yield {
                "node": node_name,
                "output": str(node_output)[:500],
            }
