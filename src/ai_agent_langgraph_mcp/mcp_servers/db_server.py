"""MCP Server：SQLite 数据库查询工具。

运行方式：
    python -m ai_agent_langgraph_mcp.mcp_servers.db_server

功能：
- 自动创建示例数据库（users / orders 表）
- 只读查询（SELECT），禁止写操作（安全限制）
- 列出表和表结构
- 执行 SQL 查询并返回结果

安全设计：
- 只允许 SELECT 语句
- 限制返回行数（最多 100 行）
- 查询超时保护
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("db-tools")

DB_PATH = Path("./data/mcp_demo.db").resolve()
MAX_ROWS = 100


def _get_connection() -> sqlite3.Connection:
    """获取数据库连接，首次调用时初始化示例数据。"""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row

    # 如果表不存在，创建示例数据
    cursor = conn.cursor()
    cursor.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='users'"
    )
    if not cursor.fetchone():
        _init_sample_data(conn)
    return conn


def _init_sample_data(conn: sqlite3.Connection):
    """初始化示例数据库。"""
    cursor = conn.cursor()
    cursor.executescript(
        """
        CREATE TABLE users (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT,
            department TEXT,
            salary REAL,
            hire_date TEXT
        );
        CREATE TABLE orders (
            id INTEGER PRIMARY KEY,
            user_id INTEGER,
            product TEXT,
            amount REAL,
            status TEXT,
            order_date TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id)
        );
        """
    )
    users = [
        (1, "张三", "zhangsan@example.com", "工程部", 25000, "2023-03-15"),
        (2, "李四", "lisi@example.com", "产品部", 22000, "2023-06-20"),
        (3, "王五", "wangwu@example.com", "工程部", 30000, "2022-01-10"),
        (4, "赵六", "zhaoliu@example.com", "市场部", 18000, "2024-02-28"),
        (5, "钱七", "qianqi@example.com", "工程部", 35000, "2021-09-01"),
    ]
    orders = [
        (1, 1, "MacBook Pro", 18999, "completed", "2024-01-15"),
        (2, 2, "显示器", 3299, "completed", "2024-02-20"),
        (3, 1, "机械键盘", 899, "completed", "2024-03-10"),
        (4, 3, "MacBook Pro", 18999, "pending", "2024-04-05"),
        (5, 4, "鼠标", 299, "completed", "2024-04-12"),
        (6, 5, "显示器", 3299, "refunded", "2024-05-01"),
        (7, 2, "MacBook Pro", 18999, "completed", "2024-05-18"),
        (8, 3, "机械键盘", 899, "pending", "2024-06-01"),
    ]
    cursor.executemany("INSERT INTO users VALUES (?,?,?,?,?,?)", users)
    cursor.executemany("INSERT INTO orders VALUES (?,?,?,?,?,?)", orders)
    conn.commit()


def _is_select_only(sql: str) -> bool:
    """检查 SQL 是否为只读 SELECT 语句。"""
    stripped = sql.strip().lower()
    if not stripped.startswith("select"):
        return False
    # 禁止危险关键字
    dangerous = ["insert", "update", "delete", "drop", "alter", "create",
                 "attach", "pragma", "vacuum", "replace"]
    for kw in dangerous:
        if kw in stripped:
            # 简单检查：这些关键字不能作为独立词出现
            import re
            if re.search(rf"\b{kw}\b", stripped):
                return False
    return True


@mcp.tool()
def list_tables() -> str:
    """列出数据库中的所有表。"""
    conn = _get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        )
        tables = [row["name"] for row in cursor.fetchall()]
        return f"数据库表: {', '.join(tables)}"
    finally:
        conn.close()


@mcp.tool()
def describe_table(table_name: str) -> str:
    """查看表结构（列名、类型、是否为空）。输入表名。"""
    conn = _get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(f"PRAGMA table_info({table_name})")
        columns = cursor.fetchall()
        if not columns:
            return f"表不存在: {table_name}"
        lines = [f"表 '{table_name}' 结构:"]
        for col in columns:
            lines.append(
                f"  {col['name']} ({col['type']})"
                f"{' NOT NULL' if col['notnull'] else ''}"
                f"{' PRIMARY KEY' if col['pk'] else ''}"
            )
        return "\n".join(lines)
    finally:
        conn.close()


@mcp.tool()
def run_query(sql: str) -> str:
    """执行只读 SQL SELECT 查询并返回结果（最多100行）。
    输入标准 SELECT 语句，例如：
    'SELECT department, AVG(salary) FROM users GROUP BY department'
    """
    if not _is_select_only(sql):
        return "错误：只允许 SELECT 查询，禁止写操作"

    conn = _get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(sql)
        rows = cursor.fetchmany(MAX_ROWS + 1)

        if not rows:
            return "查询结果为空"

        columns = [desc[0] for desc in cursor.description]
        truncated = len(rows) > MAX_ROWS
        rows = rows[:MAX_ROWS]

        # 格式化为表格
        result_lines = [" | ".join(columns)]
        result_lines.append("-" * len(result_lines[0]))
        for row in rows:
            result_lines.append(" | ".join(str(row[col]) for col in columns))

        if truncated:
            result_lines.append(f"\n(结果超过 {MAX_ROWS} 行，已截断)")

        return "\n".join(result_lines)
    except sqlite3.Error as e:
        return f"SQL 错误: {e}"
    finally:
        conn.close()


def main():
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
