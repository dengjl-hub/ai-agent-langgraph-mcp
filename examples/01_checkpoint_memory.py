"""示例 01：Checkpointer 持久化与多轮记忆。

运行：python examples/01_checkpoint_memory.py

学习点：
- 相同 thread_id 自动携带历史
- 不同 thread_id 互相隔离
- get_state_history 查看检查点
"""

import asyncio

from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel

load_dotenv()
console = Console()


async def main():
    from ai_agent_langgraph_mcp.graph.simple_checkpoint import (
        chat,
        get_thread_history,
    )

    console.print(Panel("[bold cyan]示例 01：Checkpointer 持久化记忆[/bold cyan]"))

    # 第一轮对话
    console.print("\n[bold]第 1 轮（thread=alice）：[/bold] 我叫 Alice，是后端工程师")
    r1 = await chat("我叫 Alice，是后端工程师", thread_id="alice")
    console.print(f"[green]AI:[/green] {r1['message']}")
    console.print(f"[dim]检查点数: {r1['checkpoint_count']}[/dim]")

    # 第二轮——AI 应该记得 Alice 的名字
    console.print("\n[bold]第 2 轮（thread=alice）：[/bold] 我叫什么名字？做什么的？")
    r2 = await chat("我叫什么名字？做什么的？", thread_id="alice")
    console.print(f"[green]AI:[/green] {r2['message']}")
    console.print(f"[dim]检查点数: {r2['checkpoint_count']}[/dim]")

    # 不同 thread——不应该知道 Alice
    console.print("\n[bold]第 3 轮（thread=bob）：[/bold] 我叫什么名字？")
    r3 = await chat("我叫什么名字？", thread_id="bob")
    console.print(f"[green]AI:[/green] {r3['message']}")

    # 查看历史
    console.print("\n[bold]Alice 的完整对话历史：[/bold]")
    history = get_thread_history("alice")
    for msg in history:
        role = "👤" if msg["role"] == "user" else "🤖"
        console.print(f"  {role} {msg['content'][:80]}")


if __name__ == "__main__":
    asyncio.run(main())
