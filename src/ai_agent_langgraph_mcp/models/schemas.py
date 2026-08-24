"""Pydantic 数据模型。"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


# ---- 通用 ----

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    thread_id: str = Field(default="default", description="会话线程 ID，用于持久化记忆")
    model: str | None = None


class ChatResponse(BaseModel):
    thread_id: str
    message: str
    checkpoint_count: int = 0


# ---- HITL ----

class ApprovalRequest(BaseModel):
    thread_id: str = Field(..., description="被中断的会话线程 ID")
    approved: bool = Field(..., description="True=批准继续，False=拒绝")
    feedback: str | None = Field(default=None, description="审批意见")


class InterruptInfo(BaseModel):
    thread_id: str
    interrupted: bool
    interrupt_data: Any | None = None
    current_state: dict[str, Any] = Field(default_factory=dict)


# ---- 子图 ----

class ResearchRequest(BaseModel):
    topic: str
    thread_id: str = "research-default"


class ResearchResponse(BaseModel):
    topic: str
    plan: str
    draft: str
    review: str
    final: str


# ---- MCP ----

class MCPAgentRequest(BaseModel):
    message: str
    servers: list[str] = Field(
        default_factory=lambda: ["math", "file"],
        description="要连接的 MCP Server 列表：math / file / db",
    )


class MCPToolInfo(BaseModel):
    server: str
    name: str
    description: str


class MCPAgentResponse(BaseModel):
    message: str
    tools_used: list[str] = Field(default_factory=list)
    steps: list[dict[str, Any]] = Field(default_factory=list)
