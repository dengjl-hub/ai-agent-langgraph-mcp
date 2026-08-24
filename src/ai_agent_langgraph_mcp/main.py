"""FastAPI 应用入口。"""

from __future__ import annotations

from datetime import datetime

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from ai_agent_langgraph_mcp import __version__
from ai_agent_langgraph_mcp.api import routes_graph, routes_hitl, routes_mcp

app = FastAPI(
    title="AI Agent LangGraph MCP API",
    description="W5-W6：LangGraph 高级特性 + MCP 协议实战",
    version=__version__,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(routes_graph.router)
app.include_router(routes_hitl.router)
app.include_router(routes_mcp.router)


@app.get("/")
async def health():
    return {
        "status": "ok",
        "version": __version__,
        "timestamp": datetime.now().isoformat(),
        "endpoints": {
            "graph_chat": "POST /api/graph/chat",
            "graph_history": "GET /api/graph/history/{thread_id}",
            "graph_research": "POST /api/graph/research",
            "hitl_submit": "POST /api/hitl/submit",
            "hitl_approve": "POST /api/hitl/approve",
            "hitl_status": "GET /api/hitl/status/{thread_id}",
            "mcp_tools": "GET /api/mcp/tools",
            "mcp_agent": "POST /api/mcp/agent",
            "docs": "/docs",
        },
    }
