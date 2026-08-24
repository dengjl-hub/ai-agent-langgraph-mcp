"""测试 Human-in-the-Loop 审批工作流。"""

from unittest.mock import MagicMock, patch

import pytest
from langchain_core.messages import AIMessage

from tests.conftest import make_mock_llm


class TestHITL:
    """测试 HITL 审批流程。"""

    @pytest.mark.asyncio
    async def test_submit_interrupts(self):
        """提交后应在 review 节点中断。"""
        mock_llm = MagicMock()
        mock_llm.invoke.return_value = AIMessage(content="这是草稿内容")

        with patch(
            "ai_agent_langgraph_mcp.graph.hitl_graph.get_llm",
            return_value=mock_llm,
        ):
            from ai_agent_langgraph_mcp.graph.hitl_graph import submit_for_approval

            result = await submit_for_approval("起草通知", thread_id="hitl-1")
            assert result["interrupted"] is True
            assert "草稿" in result["draft"] or "这是草稿内容" in result["draft"]

    @pytest.mark.asyncio
    async def test_approve_flow(self):
        """批准后应执行 publish 节点。"""
        call_count = 0

        def mock_invoke(messages, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                return AIMessage(content="草稿内容")
            return AIMessage(content="终稿内容")

        mock_llm = MagicMock()
        mock_llm.invoke.side_effect = mock_invoke

        with patch(
            "ai_agent_langgraph_mcp.graph.hitl_graph.get_llm",
            return_value=mock_llm,
        ):
            from ai_agent_langgraph_mcp.graph.hitl_graph import (
                approve,
                submit_for_approval,
            )

            # 提交 → 中断
            result = await submit_for_approval("起草通知", thread_id="hitl-approve")
            assert result["interrupted"] is True

            # 批准 → 继续执行
            result = await approve("hitl-approve", approved=True)
            assert result["interrupted"] is False

    @pytest.mark.asyncio
    async def test_reject_flow(self):
        """拒绝后应执行 revise 节点。"""
        call_count = 0

        def mock_invoke(messages, **kwargs):
            nonlocal call_count
            call_count += 1
            responses = ["草稿内容", "修改后的内容"]
            return AIMessage(content=responses[min(call_count - 1, 1)])

        mock_llm = MagicMock()
        mock_llm.invoke.side_effect = mock_invoke

        with patch(
            "ai_agent_langgraph_mcp.graph.hitl_graph.get_llm",
            return_value=mock_llm,
        ):
            from ai_agent_langgraph_mcp.graph.hitl_graph import (
                approve,
                submit_for_approval,
            )

            result = await submit_for_approval("起草通知", thread_id="hitl-reject")
            assert result["interrupted"] is True

            result = await approve(
                "hitl-reject", approved=False, feedback="需要修改"
            )
            assert result["interrupted"] is False

    def test_get_status_without_submit(self):
        """未提交的 thread 应返回未中断状态。"""
        from ai_agent_langgraph_mcp.graph.hitl_graph import get_status

        result = get_status("nonexistent-thread")
        assert result["interrupted"] is False
