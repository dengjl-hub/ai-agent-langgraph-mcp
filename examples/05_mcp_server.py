"""示例 05：MCP Server 独立运行 + 直接测试工具。

运行：python examples/05_mcp_server.py

学习点：
- MCP Server 是独立进程，通过 stdio 通信
- 这里不启动 Server 进程，而是直接测试工具函数
- 实际使用时，Server 由 MCP Client 自动启动
"""

from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel

load_dotenv()
console = Console()


def main():
    console.print(Panel("[bold cyan]示例 05：MCP Server 工具测试[/bold cyan]"))

    # 测试数学工具
    console.print("\n[bold]📐 数学 MCP Server：[/bold]")
    from ai_agent_langgraph_mcp.mcp_servers.math_server import (
        calculate,
        prime_check,
        statistics,
    )

    console.print(f"  calculate('(1+2)*3^2') → {calculate('(1+2)*3^2')}")
    console.print(f"  calculate('sqrt(144)') → {calculate('sqrt(144)')}")
    console.print(f"  prime_check(97) → {prime_check(97)}")
    console.print(f"  prime_check(100) → {prime_check(100)}")
    console.print(f"  statistics([1,2,3,4,5,6,7,8,9,10]) →")
    console.print(f"    {statistics([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0])}")

    # 测试文件工具
    console.print("\n[bold]📁 文件 MCP Server：[/bold]")
    from ai_agent_langgraph_mcp.mcp_servers.file_server import (
        append_file,
        file_info,
        list_files,
        read_file,
        write_file,
    )

    console.print(f"  write_file('notes.txt', ...) → {write_file('notes.txt', 'Hello MCP!\\n')}")
    console.print(f"  append_file('notes.txt', ...) → {append_file('notes.txt', '第二行内容\\n')}")
    console.print(f"  read_file('notes.txt') → {read_file('notes.txt')}")
    console.print(f"  list_files('.') → {list_files('.')}")
    console.print(f"  file_info('notes.txt') → {file_info('notes.txt')}")

    # 测试数据库工具
    console.print("\n[bold]🗄️  数据库 MCP Server：[/bold]")
    from ai_agent_langgraph_mcp.mcp_servers.db_server import (
        describe_table,
        list_tables,
        run_query,
    )

    console.print(f"  list_tables() → {list_tables()}")
    console.print(f"  describe_table('users') →")
    console.print(f"    {describe_table('users')}")
    console.print(f"  run_query('SELECT department, COUNT(*), AVG(salary) FROM users GROUP BY department') →")
    console.print(f"    {run_query('SELECT department, COUNT(*) as cnt, AVG(salary) as avg_salary FROM users GROUP BY department')}")
    console.print(f"  run_query('SELECT * FROM orders WHERE status=?') →")
    pending_orders_query = "SELECT product, amount, status FROM orders WHERE status='pending'"
    console.print(f"    {run_query(pending_orders_query)}")

    # 安全测试
    console.print("\n[bold]🔒 安全测试：[/bold]")
    console.print(f"  写操作拦截: {run_query('DROP TABLE users')}")
    console.print(f"  路径遍历拦截: {read_file('../../etc/passwd')}")


if __name__ == "__main__":
    main()
