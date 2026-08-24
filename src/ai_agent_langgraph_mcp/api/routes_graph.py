"""LangGraph 高级特性 API 路由。"""

from __future__ import annotations

from fastapi import APIRouter

from ai_agent_langgraph_mcp.graph.simple_checkpoint import chat, get_thread_history
from ai_agent_langgraph_mcp.graph.subgraph import run_research
from ai_agent_langgraph_mcp.models.schemas import (
    ChatRequest,
    ChatResponse,
    ResearchRequest,
    ResearchResponse,
)

router = APIRouter(prefix="/api/graph", tags=["graph"])


@router.post("/chat", response_model=ChatResponse)
async def graph_chat(req: ChatRequest):
    """带持久化记忆的对话（相同 thread_id 保留历史）。"""
    result = await chat(req.message, thread_id=req.thread_id)
    return ChatResponse(**result)


@router.get("/history/{thread_id}")
async def graph_history(thread_id: str):
    """获取会话历史。"""
    return {"thread_id": thread_id, "history": get_thread_history(thread_id)}


@router.post("/research", response_model=ResearchResponse)
async def graph_research(req: ResearchRequest):
    """子图研究工作流：规划→写作→审查。"""
    result = await run_research(req.topic, thread_id=req.thread_id)
    return ResearchResponse(**result)
