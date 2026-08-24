"""示例 07：多 MCP Server 协作 Agent。

运行：python examples/07_mcp_multi_server.py

学习点：
- 一个 Agent 同时连接多个 MCP Server
- Agent 自主选择工具组合解决复杂问题
- 这是企业级 Agent 的典型架构
"""

import asyncio

from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel

load_dotenv()
console = Console()


async def main():
    from ai_agent_langgraph_mcp.mcp_client.mcp_agent import run_mcp_agent

    console.print(Panel("[bold cyan]示例 07：多 MCP Server 协作 Agent[/bold cyan]"))

    # 复杂问题：需要数据库查询 + 数学计算 + 文件记录
    console.print(
        "\n[bold]复杂任务：[/bold]\n"
        "1. 查询工程部所有员工的薪资\n"
        "2. 计算他们的平均薪资和统计信息\n"
        "3. 把结果写入 report.txt\n"
    )

    result = await run_mcp_agent(
        "请帮我完成以下任务：\n"
        "1. 查询数据库中工程部(department='工程部')所有员工的薪资\n"
        "2. 计算这些薪资的平均值\n"
        "3. 把分析结果写入 report.txt 文件\n"
        "最后告诉我结果。",
        server_names=["db", "math", "file"],
    )

    console.print(f"[green]AI 最终回答：[/green]\n{result['message']}")
    console.print(f"\n[dim]使用工具: {result['tools_used']}[/dim]")
    console.print("\n[bold]执行步骤：[/bold]")
    for i, step in enumerate(result["steps"], 1):
        if step["type"] == "tool_call":
            console.print(f"  {i}. 📞 {step['tool']}({step['args']})")
        else:
            console.print(f"  {i}. ✅ {step['tool']} → {step['content'][:100]}")


if __name__ == "__main__":
    asyncio.run(main())
