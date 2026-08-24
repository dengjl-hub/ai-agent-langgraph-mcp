"""测试 FastAPI 路由。"""

from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage


@pytest.fixture
def client():
    from ai_agent_langgraph_mcp.main import app

    return TestClient(app)


class TestHealth:
    def test_health(self, client):
        r = client.get("/")
        assert r.status_code == 200
        data = r.json()
        assert data["status"] == "ok"
        assert "version" in data

    def test_docs(self, client):
        r = client.get("/docs")
        assert r.status_code == 200


class TestGraphAPI:
    def test_chat_endpoint(self, client):
        mock_llm = MagicMock()
        mock_llm.invoke.return_value = AIMessage(content="API 测试回复")

        with patch(
            "ai_agent_langgraph_mcp.graph.simple_checkpoint.get_llm",
            return_value=mock_llm,
        ):
            r = client.post(
                "/api/graph/chat",
                json={"message": "你好", "thread_id": "api-test"},
            )
            assert r.status_code == 200
            data = r.json()
            assert data["message"] == "API 测试回复"
            assert data["thread_id"] == "api-test"

    def test_history_endpoint(self, client):
        mock_llm = MagicMock()
        mock_llm.invoke.return_value = AIMessage(content="回复")

        with patch(
            "ai_agent_langgraph_mcp.graph.simple_checkpoint.get_llm",
            return_value=mock_llm,
        ):
            client.post(
                "/api/graph/chat",
                json={"message": "测试", "thread_id": "api-history"},
            )
            r = client.get("/api/graph/history/api-history")
            assert r.status_code == 200
            assert len(r.json()["history"]) >= 2


class TestHITLAPI:
    def test_submit_and_status(self, client):
        mock_llm = MagicMock()
        mock_llm.invoke.return_value = AIMessage(content="API 草稿")

        with patch(
            "ai_agent_langgraph_mcp.graph.hitl_graph.get_llm",
            return_value=mock_llm,
        ):
            r = client.post(
                "/api/hitl/submit",
                json={"message": "起草通知", "thread_id": "api-hitl"},
            )
            assert r.status_code == 200
            data = r.json()
            assert data["interrupted"] is True

            r2 = client.get("/api/hitl/status/api-hitl")
            assert r2.status_code == 200
            assert r2.json()["interrupted"] is True


class TestMCPAPI:
    def test_tools_endpoint(self, client):
        """MCP tools 列表端点应返回工具信息。"""
        from ai_agent_langgraph_mcp.mcp_client import mcp_agent

        async def mock_list(server_names):
            return [{"name": "calculate", "description": "数学计算器"}]

        with patch.object(mcp_agent, "list_mcp_tools", side_effect=mock_list):
            r = client.get("/api/mcp/tools?servers=math")
            assert r.status_code == 200
            data = r.json()
            assert len(data["tools"]) > 0
            assert data["tools"][0]["name"] == "calculate"
