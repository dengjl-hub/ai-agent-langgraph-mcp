"""示例 06：MCP Client + LangGraph Agent。

运行：python examples/06_mcp_client_agent.py

学习点：
- MultiServerMCPClient 连接 MCP Server
- 自动获取工具列表
- Agent 自主决定调用哪个工具
- 工具以独立进程运行（stdio）
"""

import asyncio

from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel

load_dotenv()
console = Console()


async def main():
    from ai_agent_langgraph_mcp.mcp_client.mcp_agent import (
        list_mcp_tools,
        run_mcp_agent,
    )

    console.print(Panel("[bold cyan]示例 06：MCP Client + LangGraph Agent[/bold cyan]"))

    # 1. 列出所有可用工具
    console.print("\n[bold]1. 连接 MCP Server，获取工具列表：[/bold]")
    tools = await list_mcp_tools(["math", "file", "db"])
    for t in tools:
        console.print(f"  🔧 {t['name']}: {t['description'][:80]}")

    # 2. 数学问题——Agent 应调用 math 工具
    console.print("\n[bold]2. 数学问题：[/bold] 计算 sqrt(144) + 2^10，并判断 97 是否为质数")
    result = await run_mcp_agent(
        "请计算 sqrt(144) + 2^10 的值，并判断 97 是否为质数",
        server_names=["math"],
    )
    console.print(f"[green]AI:[/green] {result['message']}")
    console.print(f"[dim]使用工具: {result['tools_used']}[/dim]")
    for step in result["steps"]:
        if step["type"] == "tool_call":
            console.print(f"  📞 调用 {step['tool']}({step['args']})")

    # 3. 数据库问题——Agent 应调用 db 工具
    console.print("\n[bold]3. 数据库问题：[/bold] 查询各部门平均薪资")
    result = await run_mcp_agent(
        "查询数据库中各部门的平均薪资，按平均薪资从高到低排序",
        server_names=["db"],
    )
    console.print(f"[green]AI:[/green] {result['message']}")
    console.print(f"[dim]使用工具: {result['tools_used']}[/dim]")

    # 4. 文件操作——Agent 应调用 file 工具
    console.print("\n[bold]4. 文件操作：[/bold] 写一个文件并读取")
    result = await run_mcp_agent(
        "请在 notes 目录下创建一个 todo.txt 文件，内容为 '学习MCP协议'，然后读取确认",
        server_names=["file"],
    )
    console.print(f"[green]AI:[/green] {result['message']}")
    console.print(f"[dim]使用工具: {result['tools_used']}[/dim]")


if __name__ == "__main__":
    asyncio.run(main())
