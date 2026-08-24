"""MCP Client + LangGraph Agent 集成。

学习点（W6）：
- MCP（Model Context Protocol）是 Anthropic 提出的工具协议标准
- MCP Server 以独立进程运行（stdio/SSE/HTTP），与语言无关
- MultiServerMCPClient 同时连接多个 MCP Server，统一获取工具
- 获取的工具可以直接给 LangGraph Agent 使用
- 这意味着：工具可以用任何语言写，Agent 不需要关心

架构：
    LangGraph Agent
        ↓ 调用工具
    MultiServerMCPClient
        ↓ stdio
    ┌──────┬──────┬──────┐
    │ math │ file │  db  │  ← 3 个独立 MCP Server 进程
    └──────┴──────┴──────┘
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

from langchain_mcp_adapters.client import MultiServerMCPClient

from ai_agent_langgraph_mcp.config import get_settings
from ai_agent_langgraph_mcp.llm import get_llm


def _build_mcp_config(server_names: list[str]) -> dict:
    """构建 MCP Client 配置。

    每个 server 配置：
    - command: 启动命令（python）
    - args: 脚本路径
    - transport: stdio（标准输入输出通信）
    - env: 环境变量
    """
    settings = get_settings()
    python_exe = sys.executable

    server_scripts = {
        "math": settings.get_mcp_server_path("math"),
        "file": settings.get_mcp_server_path("file"),
        "db": settings.get_mcp_server_path("db"),
    }

    config = {}
    for name in server_names:
        if name not in server_scripts:
            raise ValueError(f"未知 MCP Server: {name}，可选: {list(server_scripts.keys())}")

        env = {}
        if name == "file":
            workspace = Path(settings.mcp_file_workspace).resolve()
            workspace.mkdir(parents=True, exist_ok=True)
            env["MCP_FILE_WORKSPACE"] = str(workspace)

        config[name] = {
            "command": python_exe,
            "args": [server_scripts[name]],
            "transport": "stdio",
            "env": env,
        }
    return config


async def get_mcp_tools(server_names: list[str]) -> list:
    """连接 MCP Server 并获取工具列表。

    返回的工具是标准 LangChain Tool 对象，
    可以直接传给 LangGraph Agent。
    """
    config = _build_mcp_config(server_names)
    client = MultiServerMCPClient(config)
    tools = await client.get_tools()
    return tools, client


async def run_mcp_agent(
    message: str,
    server_names: list[str] | None = None,
) -> dict:
    """运行连接了 MCP 工具的 Agent。

    使用 langchain.agents.create_agent（LangGraph 驱动），
    Agent 会自动决定调用哪个 MCP 工具。
    """
    if server_names is None:
        server_names = ["math", "file"]

    tools, client = await get_mcp_tools(server_names)

    try:
        # 优先使用新版 create_agent（LangGraph v1.0+）
        try:
            from langchain.agents import create_agent

            agent = create_agent(
                get_llm(),
                tools,
                system_prompt=(
                    "你是一个有用的 AI 助手，可以使用提供的工具来回答问题。"
                    "当需要计算、文件操作或数据库查询时，请主动调用对应工具。"
                    "用中文回答。"
                ),
            )
        except ImportError:
            from langgraph.prebuilt import create_react_agent

            agent = create_react_agent(
                get_llm(),
                tools,
                prompt=(
                    "你是一个有用的 AI 助手，可以使用提供的工具来回答问题。"
                    "当需要计算、文件操作或数据库查询时，请主动调用对应工具。"
                    "用中文回答。"
                ),
            )

        # 执行 Agent
        result = await agent.ainvoke({"messages": [("user", message)]})

        # 提取最终回答和工具调用记录
        final_message = result["messages"][-1].content
        tools_used = []
        steps = []
        for msg in result["messages"]:
            msg_type = msg.__class__.__name__
            if msg_type == "ToolMessage":
                tools_used.append(msg.name)
                steps.append(
                    {
                        "type": "tool_result",
                        "tool": msg.name,
                        "content": str(msg.content)[:300],
                    }
                )
            elif hasattr(msg, "tool_calls") and msg.tool_calls:
                for tc in msg.tool_calls:
                    steps.append(
                        {
                            "type": "tool_call",
                            "tool": tc["name"],
                            "args": tc["args"],
                        }
                    )

        return {
            "message": final_message,
            "tools_used": tools_used,
            "steps": steps,
        }
    finally:
        # 清理 MCP 客户端连接
        if hasattr(client, "close"):
            try:
                await client.close()
            except Exception:
                pass


async def list_mcp_tools(server_names: list[str] | None = None) -> list[dict]:
    """列出所有可用的 MCP 工具信息。"""
    if server_names is None:
        server_names = ["math", "file", "db"]

    tools, client = await get_mcp_tools(server_names)
    try:
        result = []
        for tool in tools:
            result.append(
                {
                    "name": tool.name,
                    "description": tool.description[:200] if tool.description else "",
                }
            )
        return result
    finally:
        if hasattr(client, "close"):
            try:
                await client.close()
            except Exception:
                pass
