"""LangGraph Checkpointer 持久化与多轮记忆。

学习点（W5）：
- Checkpointer 在每个节点执行后自动保存状态
- thread_id 隔离不同会话
- 相同 thread_id 再次调用时自动恢复历史
- MemorySaver（开发）→ SqliteSaver/PostgresSaver（生产）
- get_state_history 可以回溯执行历史
"""

from __future__ import annotations

from typing import Annotated, TypedDict

from langchain_core.messages import AIMessage, HumanMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages

from ai_agent_langgraph_mcp.llm import get_llm


class ChatState(TypedDict):
    """对话状态，messages 使用 add_messages reducer 自动追加。"""

    messages: Annotated[list, add_messages]


def _build_chat_graph(checkpointer=None):
    """构建带持久化的对话图。"""

    def chatbot(state: ChatState) -> dict:
        llm = get_llm()
        response = llm.invoke(state["messages"])
        return {"messages": [response]}

    graph = StateGraph(ChatState)
    graph.add_node("chatbot", chatbot)
    graph.add_edge(START, "chatbot")
    graph.add_edge("chatbot", END)

    return graph.compile(checkpointer=checkpointer)


# 全局 checkpointer（生产环境应替换为 SqliteSaver / PostgresSaver）
_checkpointer = MemorySaver()
_graph = _build_chat_graph(_checkpointer)


def _config(thread_id: str) -> dict:
    return {"configurable": {"thread_id": thread_id}}


async def chat(message: str, thread_id: str = "default") -> dict:
    """发送消息，自动携带该 thread 的历史记忆。"""
    result = await _graph.ainvoke(
        {"messages": [HumanMessage(content=message)]},
        config=_config(thread_id),
    )
    last_message = result["messages"][-1]
    return {
        "thread_id": thread_id,
        "message": last_message.content,
        "checkpoint_count": len(list(_graph.get_state_history(_config(thread_id)))),
    }


def get_thread_history(thread_id: str) -> list[dict]:
    """获取会话历史消息。"""
    state = _graph.get_state(_config(thread_id))
    messages = state.values.get("messages", [])
    history = []
    for msg in messages:
        if isinstance(msg, (HumanMessage, AIMessage)):
            history.append(
                {
                    "role": "user" if isinstance(msg, HumanMessage) else "assistant",
                    "content": msg.content,
                }
            )
    return history


def list_threads() -> list[str]:
    """列出所有有记录的 thread_id。"""
    return list(_checkpointer.list({})) if hasattr(_checkpointer, "list") else []
