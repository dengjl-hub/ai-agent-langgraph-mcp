"""示例 02：Human-in-the-Loop 人工审批工作流。

运行：python examples/02_human_in_the_loop.py

学习点：
- interrupt() 暂停图执行
- 外部审批后 Command(resume=...) 恢复
- 批准和拒绝两条分支
"""

import asyncio

from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel

load_dotenv()
console = Console()


async def main():
    from ai_agent_langgraph_mcp.graph.hitl_graph import (
        approve,
        get_status,
        submit_for_approval,
    )

    console.print(Panel("[bold cyan]示例 02：Human-in-the-Loop 审批工作流[/bold cyan]"))

    thread_id = "approval-demo-1"

    # 1. 提交审批请求
    console.print("\n[bold]1. 提交审批请求：[/bold] 起草一份关于下周五团队建设的通知")
    result = await submit_for_approval(
        "起草一份关于下周五团队建设活动的部门通知",
        thread_id=thread_id,
    )

    if result["interrupted"]:
        console.print("\n[yellow]⏸  图已中断，等待人工审批[/yellow]")
        console.print(Panel(result["draft"], title="待审批草稿", border_style="yellow"))

        # 2. 模拟人工审批——这里先拒绝
        console.print("\n[bold]2. 审批：[/bold] 拒绝，要求修改（加入具体时间地点）")
        result = await approve(
            thread_id,
            approved=False,
            feedback="请加入具体时间（周五下午2点）和地点（公司3楼会议室）",
        )
        console.print(f"\n[green]修改结果：[/green]\n{result.get('draft', '')}")
    else:
        console.print("[green]工作流已完成[/green]")
        for msg in result.get("messages", []):
            console.print(f"  {msg}")

    # 3. 第二个审批示例——直接批准
    thread_id2 = "approval-demo-2"
    console.print("\n" + "=" * 60)
    console.print("\n[bold]3. 第二个请求：[/bold] 起草元旦放假通知")
    result2 = await submit_for_approval("起草元旦放假通知", thread_id=thread_id2)

    if result2["interrupted"]:
        console.print(Panel(result2["draft"], title="待审批草稿", border_style="yellow"))
        console.print("\n[bold]4. 审批：[/bold] 批准")
        result2 = await approve(thread_id2, approved=True)
        console.print(f"\n[green]已发布：[/green]\n{result2.get('messages', '')}")


if __name__ == "__main__":
    asyncio.run(main())
