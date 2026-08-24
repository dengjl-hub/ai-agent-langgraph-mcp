"""MCP Agent API 路由。"""

from __future__ import annotations

from fastapi import APIRouter

from ai_agent_langgraph_mcp.mcp_client.mcp_agent import list_mcp_tools, run_mcp_agent
from ai_agent_langgraph_mcp.models.schemas import MCPAgentRequest, MCPAgentResponse, MCPToolInfo

router = APIRouter(prefix="/api/mcp", tags=["mcp"])


@router.get("/tools")
async def mcp_list_tools(servers: str = "math,file,db"):
    """列出 MCP Server 提供的工具。"""
    server_list = [s.strip() for s in servers.split(",") if s.strip()]
    tools = await list_mcp_tools(server_list)
    return {"servers": server_list, "tools": tools}


@router.post("/agent", response_model=MCPAgentResponse)
async def mcp_agent(req: MCPAgentRequest):
    """运行连接了 MCP 工具的 LangGraph Agent。"""
    result = await run_mcp_agent(req.message, server_names=req.servers)
    return MCPAgentResponse(**result)
