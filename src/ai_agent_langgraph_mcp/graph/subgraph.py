"""子图（Subgraph）—— 多阶段研究工作流。

学习点（W5）：
- 子图是编译后的图，可以作为父图的节点
- 子图有自己的状态 schema，父图通过状态映射传递数据
- 适用于：复杂工作流拆分、多 Agent 协作、模块化复用
- 本例实现一个"研究→写作→审查"三阶段工作流
"""

from __future__ import annotations

from typing import TypedDict

from langchain_core.messages import HumanMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from ai_agent_langgraph_mcp.llm import get_llm


# ============================================================
#  子图 1：规划阶段
# ============================================================


class PlanState(TypedDict):
    topic: str
    plan: str


def _planner_node(state: PlanState) -> dict:
    llm = get_llm(temperature=0.3)
    resp = llm.invoke(
        [
            HumanMessage(
                content=f"请为主题「{state['topic']}」制定一个3点研究大纲，"
                f"每点一句话，简洁明了。"
            )
        ]
    )
    return {"plan": resp.content}


def build_planner_subgraph():
    """构建规划子图。"""
    g = StateGraph(PlanState)
    g.add_node("planner", _planner_node)
    g.add_edge(START, "planner")
    g.add_edge("planner", END)
    return g.compile()


# ============================================================
#  子图 2：写作阶段
# ============================================================


class DraftState(TypedDict):
    topic: str
    plan: str
    draft: str


def _writer_node(state: DraftState) -> dict:
    llm = get_llm(temperature=0.5)
    resp = llm.invoke(
        [
            HumanMessage(
                content=f"根据以下大纲，写一段关于「{state['topic']}」的短文（200字以内）：\n{state['plan']}"
            )
        ]
    )
    return {"draft": resp.content}


def build_writer_subgraph():
    """构建写作子图。"""
    g = StateGraph(DraftState)
    g.add_node("writer", _writer_node)
    g.add_edge(START, "writer")
    g.add_edge("writer", END)
    return g.compile()


# ============================================================
#  子图 3：审查阶段
# ============================================================


class ReviewState(TypedDict):
    topic: str
    draft: str
    review: str
    final: str


def _reviewer_node(state: ReviewState) -> dict:
    llm = get_llm(temperature=0.2)
    resp = llm.invoke(
        [
            HumanMessage(
                content=f"请审查以下关于「{state['topic']}」的短文，"
                f"指出优点和不足，并给出修改后的终稿：\n\n{state['draft']}"
            )
        ]
    )
    return {"review": resp.content, "final": resp.content}


def build_reviewer_subgraph():
    """构建审查子图。"""
    g = StateGraph(ReviewState)
    g.add_node("reviewer", _reviewer_node)
    g.add_edge(START, "reviewer")
    g.add_edge("reviewer", END)
    return g.compile()


# ============================================================
#  父图：组合三个子图
# ============================================================


class ResearchState(TypedDict):
    topic: str
    plan: str
    draft: str
    review: str
    final: str


def build_research_graph():
    """构建研究工作流父图。

    START → planner(子图) → writer(子图) → reviewer(子图) → END

    每个子图独立编译，可以单独测试和复用。
    父图负责在子图之间传递状态。
    """
    planner = build_planner_subgraph()
    writer = build_writer_subgraph()
    reviewer = build_reviewer_subgraph()

    # 包装子图为父图节点，做状态映射
    def run_planner(state: ResearchState) -> dict:
        result = planner.invoke({"topic": state["topic"]})
        return {"plan": result["plan"]}

    def run_writer(state: ResearchState) -> dict:
        result = writer.invoke(
            {"topic": state["topic"], "plan": state["plan"]}
        )
        return {"draft": result["draft"]}

    def run_reviewer(state: ResearchState) -> dict:
        result = reviewer.invoke(
            {"topic": state["topic"], "draft": state["draft"]}
        )
        return {"review": result["review"], "final": result["final"]}

    graph = StateGraph(ResearchState)
    graph.add_node("planner", run_planner)
    graph.add_node("writer", run_writer)
    graph.add_node("reviewer", run_reviewer)

    graph.add_edge(START, "planner")
    graph.add_edge("planner", "writer")
    graph.add_edge("writer", "reviewer")
    graph.add_edge("reviewer", END)

    return graph.compile(checkpointer=MemorySaver())


# 全局实例
_research_graph = build_research_graph()


async def run_research(topic: str, thread_id: str = "research-default") -> dict:
    """执行完整研究工作流。"""
    result = await _research_graph.ainvoke(
        {"topic": topic},
        config={"configurable": {"thread_id": thread_id}},
    )
    return result
