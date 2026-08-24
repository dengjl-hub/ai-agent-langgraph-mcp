"""Human-in-the-Loop API 路由。"""

from __future__ import annotations

from fastapi import APIRouter

from ai_agent_langgraph_mcp.graph.hitl_graph import approve, get_status, submit_for_approval
from ai_agent_langgraph_mcp.models.schemas import ApprovalRequest, ChatRequest, InterruptInfo

router = APIRouter(prefix="/api/hitl", tags=["hitl"])


@router.post("/submit", response_model=InterruptInfo)
async def hitl_submit(req: ChatRequest):
    """提交审批请求（图会在审批节点中断）。"""
    result = await submit_for_approval(req.message, thread_id=req.thread_id)
    return InterruptInfo(**result)


@router.post("/approve", response_model=InterruptInfo)
async def hitl_approve(req: ApprovalRequest):
    """审批后恢复执行。"""
    result = await approve(req.thread_id, req.approved, req.feedback or "")
    return InterruptInfo(**result)


@router.get("/status/{thread_id}", response_model=InterruptInfo)
async def hitl_status(thread_id: str):
    """查看审批状态。"""
    result = get_status(thread_id)
    return InterruptInfo(**result)
