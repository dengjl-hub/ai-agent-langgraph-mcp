"""示例 03：子图（Subgraph）多阶段工作流。

运行：python examples/03_subgraph.py

学习点：
- 子图独立编译，可单独测试
- 父图组合多个子图
- 状态在子图之间传递
"""

import asyncio

from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel

load_dotenv()
console = Console()


async def main():
    from ai_agent_langgraph_mcp.graph.subgraph import run_research

    console.print(Panel("[bold cyan]示例 03：子图工作流（规划→写作→审查）[/bold cyan]"))

    topic = "MCP 协议对 AI Agent 生态的影响"
    console.print(f"\n[bold]研究主题：[/bold]{topic}\n")

    result = await run_research(topic, thread_id="research-demo")

    console.print(Panel(result["plan"], title="📋 规划子图输出", border_style="blue"))
    console.print(Panel(result["draft"], title="✍️  写作子图输出", border_style="green"))
    console.print(Panel(result["final"], title="🔍 审查子图输出（终稿）", border_style="magenta"))


if __name__ == "__main__":
    asyncio.run(main())
