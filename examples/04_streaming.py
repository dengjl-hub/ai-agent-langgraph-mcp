"""示例 04：流式输出。

运行：python examples/04_streaming.py

学习点：
- astream_events：token 级别流式
- astream(stream_mode="updates")：节点级别流式
"""

import asyncio

from dotenv import load_dotenv
from rich.console import Console

load_dotenv()
console = Console()


async def main():
    from ai_agent_langgraph_mcp.graph.streaming_graph import stream_steps, stream_tokens

    console.print("[bold cyan]示例 04：流式输出[/bold cyan]\n")

    # 1. Token 级别流式
    console.print("[bold]1. Token 级别流式输出：[/bold]")
    console.print("[dim]（逐字打印，模拟 ChatGPT 效果）[/dim]\n")
    console.print("[green]AI:[/green] ", end="")
    async for token in stream_tokens("用一句话解释什么是 MCP 协议"):
        console.print(token, end="", highlight=False)
    console.print("\n")

    # 2. 节点级别流式
    console.print("\n[bold]2. 节点级别流式输出：[/bold]")
    console.print("[dim]（每个节点完成后输出，展示执行进度）[/dim]\n")
    async for step in stream_steps("什么是 LangGraph 子图？"):
        console.print(f"  [blue]▶ 节点 '{step['node']}' 完成[/blue]")
        console.print(f"    {step['output'][:100]}...")


if __name__ == "__main__":
    asyncio.run(main())
