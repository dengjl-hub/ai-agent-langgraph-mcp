"""测试 MCP Server 工具函数。"""

import os
import tempfile
from pathlib import Path

import pytest


class TestMathServer:
    """测试数学 MCP Server。"""

    def test_calculate_basic(self):
        from ai_agent_langgraph_mcp.mcp_servers.math_server import calculate

        assert "9" in calculate("(1+2)*3")
        assert "12" in calculate("sqrt(144)")

    def test_calculate_power(self):
        from ai_agent_langgraph_mcp.mcp_servers.math_server import calculate

        assert "8" in calculate("2^3")

    def test_calculate_rejects_illegal_chars(self):
        from ai_agent_langgraph_mcp.mcp_servers.math_server import calculate

        result = calculate("__import__('os').system('ls')")
        assert "非法字符" in result or "错误" in result

    def test_prime_check(self):
        from ai_agent_langgraph_mcp.mcp_servers.math_server import prime_check

        assert "是质数" in prime_check(97)
        assert "不是质数" in prime_check(100)
        assert "不是质数" in prime_check(1)

    def test_statistics(self):
        from ai_agent_langgraph_mcp.mcp_servers.math_server import statistics

        result = statistics([1.0, 2.0, 3.0, 4.0, 5.0])
        assert "5" in result  # 个数
        assert "15" in result  # 总和
        assert "3.0" in result  # 平均值

    def test_statistics_empty(self):
        from ai_agent_langgraph_mcp.mcp_servers.math_server import statistics

        assert "为空" in statistics([])


class TestFileServer:
    """测试文件 MCP Server。"""

    @pytest.fixture(autouse=True)
    def setup_workspace(self, tmp_path, monkeypatch):
        """每个测试用独立的沙箱目录。"""
        import ai_agent_langgraph_mcp.mcp_servers.file_server as fs

        monkeypatch.setattr(fs, "WORKSPACE", tmp_path.resolve())
        self.workspace = tmp_path.resolve()
        yield

    def test_write_and_read(self):
        from ai_agent_langgraph_mcp.mcp_servers.file_server import read_file, write_file

        write_file("test.txt", "hello world")
        assert "hello world" in read_file("test.txt")

    def test_append(self):
        from ai_agent_langgraph_mcp.mcp_servers.file_server import (
            append_file,
            read_file,
            write_file,
        )

        write_file("test.txt", "line1\n")
        append_file("test.txt", "line2\n")
        content = read_file("test.txt")
        assert "line1" in content
        assert "line2" in content

    def test_list_files(self):
        from ai_agent_langgraph_mcp.mcp_servers.file_server import (
            list_files,
            write_file,
        )

        write_file("a.txt", "a")
        write_file("b.txt", "b")
        result = list_files(".")
        assert "a.txt" in result
        assert "b.txt" in result

    def test_path_traversal_blocked(self):
        from ai_agent_langgraph_mcp.mcp_servers.file_server import read_file

        result = read_file("../../etc/passwd")
        assert "拒绝" in result or "错误" in result

    def test_file_info(self):
        from ai_agent_langgraph_mcp.mcp_servers.file_server import file_info, write_file

        write_file("info.txt", "test content")
        result = file_info("info.txt")
        assert "12" in result  # 文件大小
        assert "info.txt" in result


class TestDBServer:
    """测试数据库 MCP Server。"""

    @pytest.fixture(autouse=True)
    def setup_db(self, tmp_path, monkeypatch):
        import ai_agent_langgraph_mcp.mcp_servers.db_server as db

        db_path = tmp_path / "test.db"
        monkeypatch.setattr(db, "DB_PATH", db_path.resolve())
        yield

    def test_list_tables(self):
        from ai_agent_langgraph_mcp.mcp_servers.db_server import list_tables

        result = list_tables()
        assert "users" in result
        assert "orders" in result

    def test_describe_table(self):
        from ai_agent_langgraph_mcp.mcp_servers.db_server import describe_table

        result = describe_table("users")
        assert "name" in result
        assert "salary" in result

    def test_run_query_select(self):
        from ai_agent_langgraph_mcp.mcp_servers.db_server import run_query

        result = run_query("SELECT COUNT(*) as cnt FROM users")
        assert "5" in result  # 5 个示例用户

    def test_run_query_group_by(self):
        from ai_agent_langgraph_mcp.mcp_servers.db_server import run_query

        result = run_query(
            "SELECT department, AVG(salary) as avg_sal FROM users GROUP BY department"
        )
        assert "工程部" in result

    def test_run_query_blocks_write(self):
        from ai_agent_langgraph_mcp.mcp_servers.db_server import run_query

        assert "只允许" in run_query("DROP TABLE users")
        assert "只允许" in run_query("DELETE FROM users")
        assert "只允许" in run_query("INSERT INTO users VALUES (1,'a','b','c',1,'d')")

    def test_run_query_invalid_sql(self):
        from ai_agent_langgraph_mcp.mcp_servers.db_server import run_query

        result = run_query("SELECT * FROM nonexistent_table")
        assert "错误" in result or "no such table" in result.lower()
