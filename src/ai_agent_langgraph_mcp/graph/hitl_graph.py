"""Human-in-the-Loop（HITL）—— 人工审批工作流。

学习点（W5）：
- interrupt() 在节点中暂停图执行，等待外部输入
- 暂停时状态被 checkpointer 保存
- 外部审批后，用 Command(resume=...) 恢复执行
- 适用于：高风险操作确认、内容审核、人工编辑
- 这是企业级 Agent 的关键特性（面试官很关注）
"""

from __future__ import annotations

from typing import Annotated, TypedDict

from langchain_core.messages import AIMessage, HumanMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.types import Command, interrupt

from ai_agent_langgraph_mcp.llm import get_llm


class ApprovalState(TypedDict):
    """审批工作流状态。"""

    messages: Annotated[list, add_messages]
    draft: str
    approved: bool
    feedback: str


def _draft_node(state: ApprovalState) -> dict:
    """节点1：LLM 生成草稿（如邮件、公告、代码）。"""
    llm = get_llm(temperature=0.5)
    user_request = state["messages"][-1].content
    prompt = (
        f"请根据以下需求起草一份正式通知（不超过200字）：\n{user_request}"
    )
    response = llm.invoke([HumanMessage(content=prompt)])
    return {"draft": response.content}


def _review_node(state: ApprovalState) -> dict:
    """节点2：人工审批中断点。

    interrupt() 会暂停图执行，把草稿返回给外部等待审批。
    恢复时，interrupt() 的返回值就是传入的 Command(resume=...) 数据。
    """
    approval = interrupt(
        {
            "type": "approval_required",
            "draft": state["draft"],
            "message": "草稿已生成，请审批。批准后将发布，拒绝时请提供修改意见。",
        }
    )
    # approval 来自 resume 数据
    return {
        "approved": approval.get("approved", False),
        "feedback": approval.get("feedback", ""),
    }


def _publish_node(state: ApprovalState) -> dict:
    """节点3：发布（批准后执行）。"""
    llm = get_llm(temperature=0.3)
    final = llm.invoke(
        [
            HumanMessage(
                content=f"以下通知已获批准，请确认终稿并输出：\n{state['draft']}"
            )
        ]
    )
    return {"messages": [AIMessage(content=f"[已发布]\n{final.content}")]}


def _revise_node(state: ApprovalState) -> dict:
    """节点3（拒绝分支）：根据反馈修改草稿。"""
    llm = get_llm(temperature=0.5)
    revised = llm.invoke(
        [
            HumanMessage(
                content=f"请根据以下反馈修改这份通知草稿：\n\n"
                f"草稿：{state['draft']}\n\n反馈：{state['feedback']}"
            )
        ]
    )
    return {
        "draft": revised.content,
        "messages": [AIMessage(content=f"[已修改]\n{revised.content}")],
    }


def _route_after_review(state: ApprovalState) -> str:
    """条件路由：批准→发布，拒绝→修改。"""
    return "publish" if state.get("approved") else "revise"


def build_hitl_graph():
    """构建 HITL 审批工作流图。

    START → draft → review(interrupt)
                       ├─ approved → publish → END
                       └─ rejected → revise → END
    """
    checkpointer = MemorySaver()

    graph = StateGraph(ApprovalState)
    graph.add_node("draft", _draft_node)
    graph.add_node("review", _review_node)
    graph.add_node("publish", _publish_node)
    graph.add_node("revise", _revise_node)

    graph.add_edge(START, "draft")
    graph.add_edge("draft", "review")
    graph.add_conditional_edges(
        "review",
        _route_after_review,
        {"publish": "publish", "revise": "revise"},
    )
    graph.add_edge("publish", END)
    graph.add_edge("revise", END)

    return graph.compile(checkpointer=checkpointer)


# 全局图实例
_hitl_graph = build_hitl_graph()


def _config(thread_id: str) -> dict:
    return {"configurable": {"thread_id": thread_id}}


async def submit_for_approval(request_text: str, thread_id: str) -> dict:
    """提交审批请求，图会在 review 节点中断。"""
    result = await _hitl_graph.ainvoke(
        {"messages": [HumanMessage(content=request_text)]},
        config=_config(thread_id),
    )
    return _extract_interrupt(thread_id, result)


def _extract_interrupt(thread_id: str, result: dict | None = None) -> dict:
    """从中断状态中提取审批信息。"""
    state = _hitl_graph.get_state(_config(thread_id))

    # 检查是否有中断
    if state.tasks and hasattr(state.tasks[0], "interrupts") and state.tasks[0].interrupts:
        interrupt_data = state.tasks[0].interrupts[0].value
        return {
            "thread_id": thread_id,
            "interrupted": True,
            "interrupt_data": interrupt_data,
            "draft": state.values.get("draft", ""),
        }

    # 没有中断，说明已完成
    return {
        "thread_id": thread_id,
        "interrupted": False,
        "interrupt_data": None,
        "draft": state.values.get("draft", ""),
        "messages": [
            {"role": m.type, "content": m.content}
            for m in state.values.get("messages", [])
        ],
    }


async def approve(thread_id: str, approved: bool, feedback: str = "") -> dict:
    """审批后恢复执行。"""
    result = await _hitl_graph.ainvoke(
        Command(resume={"approved": approved, "feedback": feedback}),
        config=_config(thread_id),
    )
    return _extract_interrupt(thread_id, result)


def get_status(thread_id: str) -> dict:
    """查看审批状态。"""
    return _extract_interrupt(thread_id)
