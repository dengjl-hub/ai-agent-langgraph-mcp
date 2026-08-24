"""测试 LangGraph Checkpoint 和子图。"""

from unittest.mock import MagicMock, patch

import pytest
from langchain_core.messages import AIMessage

from tests.conftest import make_mock_llm


class TestCheckpointChat:
    """测试持久化对话。"""

    @pytest.mark.asyncio
    async def test_chat_returns_response(self):
        with patch(
            "ai_agent_langgraph_mcp.graph.simple_checkpoint.get_llm",
            return_value=make_mock_llm("你好 Alice！"),
        ):
            from ai_agent_langgraph_mcp.graph.simple_checkpoint import chat

            result = await chat("我叫 Alice", thread_id="test-1")
            assert result["message"] == "你好 Alice！"
            assert result["thread_id"] == "test-1"
            assert result["checkpoint_count"] >= 1

    @pytest.mark.asyncio
    async def test_chat_history_persists(self):
        """两次对话后历史应包含 2 轮消息。"""
        mock_llm = MagicMock()
        # 每次 invoke 返回新的 AIMessage 实例，避免被 add_messages 去重
        mock_llm.invoke.side_effect = lambda *a, **kw: AIMessage(content="回复")

        with patch(
            "ai_agent_langgraph_mcp.graph.simple_checkpoint.get_llm",
            return_value=mock_llm,
        ):
            from ai_agent_langgraph_mcp.graph.simple_checkpoint import (
                chat,
                get_thread_history,
            )

            await chat("第一条", thread_id="test-history")
            await chat("第二条", thread_id="test-history")

            history = get_thread_history("test-history")
            assert len(history) == 4  # 2 user + 2 assistant
            assert history[0]["role"] == "user"
            assert history[1]["role"] == "assistant"

    @pytest.mark.asyncio
    async def test_different_threads_isolated(self):
        """不同 thread_id 的历史互相隔离。"""
        with patch(
            "ai_agent_langgraph_mcp.graph.simple_checkpoint.get_llm",
            return_value=make_mock_llm("回复"),
        ):
            from ai_agent_langgraph_mcp.graph.simple_checkpoint import (
                chat,
                get_thread_history,
            )

            await chat("thread A 的消息", thread_id="thread-a")
            await chat("thread B 的消息", thread_id="thread-b")

            history_a = get_thread_history("thread-a")
            history_b = get_thread_history("thread-b")
            assert len(history_a) == 2
            assert len(history_b) == 2


class TestSubgraph:
    """测试子图工作流。"""

    @pytest.mark.asyncio
    async def test_research_workflow(self):
        from ai_agent_langgraph_mcp.graph.subgraph import run_research

        call_count = 0

        def mock_invoke(messages):
            nonlocal call_count
            call_count += 1
            responses = ["大纲内容", "草稿内容", "审查和终稿内容"]
            from langchain_core.messages import AIMessage

            return AIMessage(content=responses[call_count - 1])

        mock_llm = MagicMock()
        mock_llm.invoke.side_effect = mock_invoke

        with patch(
            "ai_agent_langgraph_mcp.graph.subgraph.get_llm",
            return_value=mock_llm,
        ):
            result = await run_research("测试主题", thread_id="sub-test")
            assert result["plan"] == "大纲内容"
            assert result["draft"] == "草稿内容"
            assert result["final"] == "审查和终稿内容"
            assert call_count == 3  # planner + writer + reviewer
