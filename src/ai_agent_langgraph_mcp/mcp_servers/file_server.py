"""MCP Server：文件操作工具（沙箱限制）。

运行方式：
    python -m ai_agent_langgraph_mcp.mcp_servers.file_server

安全设计：
- 所有操作限制在 MCP_FILE_WORKSPACE 目录内（沙箱）
- 路径遍历攻击防护（检查 resolve 后是否在沙箱内）
- 禁止访问沙箱外的文件
"""

from __future__ import annotations

import os
from pathlib import Path

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("file-tools")

# 沙箱根目录
WORKSPACE = Path(os.environ.get("MCP_FILE_WORKSPACE", "./data/mcp_workspace")).resolve()
WORKSPACE.mkdir(parents=True, exist_ok=True)


def _safe_path(relative_path: str) -> Path:
    """将相对路径解析为沙箱内的绝对路径，防止路径遍历。"""
    target = (WORKSPACE / relative_path).resolve()
    if not str(target).startswith(str(WORKSPACE)):
        raise ValueError(f"访问被拒绝：路径 '{relative_path}' 超出沙箱范围")
    return target


@mcp.tool()
def list_files(directory: str = ".") -> str:
    """列出沙箱目录中的文件和子目录。输入相对路径，如 '.' 或 'subdir'。"""
    try:
        target = _safe_path(directory)
        if not target.exists():
            return f"目录不存在: {directory}"
        if not target.is_dir():
            return f"不是目录: {directory}"

        items = []
        for item in sorted(target.iterdir()):
            prefix = "📁 " if item.is_dir() else "📄 "
            size = f" ({item.stat().st_size} bytes)" if item.is_file() else ""
            items.append(f"{prefix}{item.name}{size}")
        return f"目录 '{directory}' 内容:\n" + "\n".join(items) if items else f"目录 '{directory}' 为空"
    except ValueError as e:
        return str(e)


@mcp.tool()
def read_file(filename: str) -> str:
    """读取沙箱中的文本文件内容。输入文件相对路径。"""
    try:
        target = _safe_path(filename)
        if not target.exists():
            return f"文件不存在: {filename}"
        if not target.is_file():
            return f"不是文件: {filename}"
        content = target.read_text(encoding="utf-8")
        if len(content) > 5000:
            return content[:5000] + f"\n... (文件共 {len(content)} 字符，已截断)"
        return content
    except ValueError as e:
        return str(e)
    except UnicodeDecodeError:
        return "错误：文件不是文本文件或编码不支持"


@mcp.tool()
def write_file(filename: str, content: str) -> str:
    """向沙箱中写入文本文件（覆盖已有文件）。输入文件相对路径和内容。"""
    try:
        target = _safe_path(filename)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return f"文件已写入: {filename} ({len(content)} 字符)"
    except ValueError as e:
        return str(e)
    except Exception as e:
        return f"写入失败: {e}"


@mcp.tool()
def append_file(filename: str, content: str) -> str:
    """向沙箱中的文本文件追加内容。输入文件相对路径和要追加的内容。"""
    try:
        target = _safe_path(filename)
        target.parent.mkdir(parents=True, exist_ok=True)
        with open(target, "a", encoding="utf-8") as f:
            f.write(content)
        return f"内容已追加到: {filename}"
    except ValueError as e:
        return str(e)


@mcp.tool()
def file_info(filename: str) -> str:
    """查看沙箱中文件的信息：大小、修改时间等。"""
    import time

    try:
        target = _safe_path(filename)
        if not target.exists():
            return f"文件不存在: {filename}"
        stat = target.stat()
        mtime = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(stat.st_mtime))
        return (
            f"文件信息: {filename}\n"
            f"  类型: {'目录' if target.is_dir() else '文件'}\n"
            f"  大小: {stat.st_size} bytes\n"
            f"  修改时间: {mtime}"
        )
    except ValueError as e:
        return str(e)


def main():
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
