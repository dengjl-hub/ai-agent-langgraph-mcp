"""MCP Server：数学计算工具。

运行方式（独立进程）：
    python -m ai_agent_langgraph_mcp.mcp_servers.math_server
    或：mcp-math-server

这是一个标准的 MCP Server，通过 stdio 与 Client 通信。
任何支持 MCP 的客户端（Claude Desktop、LangGraph Agent 等）都可以连接。
"""

from __future__ import annotations

import math

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("math-tools")


@mcp.tool()
def calculate(expression: str) -> str:
    """数学计算器。输入数学表达式（如 '2+3*4'、'(1+2)^3'），返回计算结果。
    支持 +、-、*、/、%、^（幂）和括号，以及 math 库函数如 sqrt、sin、cos。
    """
    allowed = set("0123456789+-*/().%^e epsqrtincosalogbmi ")
    if not all(c in allowed for c in expression):
        return f"错误：表达式包含非法字符: {expression}"
    try:
        expression = expression.replace("^", "**")
        # 允许 math 库的常用函数
        safe_names = {
            "sqrt": math.sqrt, "sin": math.sin, "cos": math.cos,
            "tan": math.tan, "log": math.log, "log10": math.log10,
            "pi": math.pi, "e": math.e, "abs": abs, "round": round,
            "pow": pow, "min": min, "max": max,
        }
        result = eval(expression, {"__builtins__": {}}, safe_names)  # noqa: S307
        return f"计算结果: {expression} = {result}"
    except Exception as e:
        return f"计算错误: {e}"


@mcp.tool()
def prime_check(n: int) -> str:
    """判断一个整数是否为质数。输入正整数 n。"""
    if n < 2:
        return f"{n} 不是质数"
    if n < 4:
        return f"{n} 是质数"
    if n % 2 == 0:
        return f"{n} 不是质数（偶数）"
    for i in range(3, int(n**0.5) + 1, 2):
        if n % i == 0:
            return f"{n} 不是质数（能被 {i} 整除）"
    return f"{n} 是质数"


@mcp.tool()
def statistics(numbers: list[float]) -> str:
    """计算一组数字的统计信息：个数、总和、平均值、最大值、最小值。
    输入数字列表，如 [1.0, 2.0, 3.0, 4.0, 5.0]。
    """
    if not numbers:
        return "错误：数字列表为空"
    n = len(numbers)
    total = sum(numbers)
    mean = total / n
    sorted_nums = sorted(numbers)
    median = (
        sorted_nums[n // 2]
        if n % 2 == 1
        else (sorted_nums[n // 2 - 1] + sorted_nums[n // 2]) / 2
    )
    return (
        f"统计结果:\n"
        f"  个数: {n}\n"
        f"  总和: {total}\n"
        f"  平均值: {mean:.4f}\n"
        f"  中位数: {median}\n"
        f"  最大值: {max(numbers)}\n"
        f"  最小值: {min(numbers)}"
    )


def main():
    """启动 MCP Server（stdio transport）。"""
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
