"""pytest 配置。"""

import os
import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from langchain_core.messages import AIMessage

# 确保 src 在 path 中
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

# 测试前设置 dummy API key（避免初始化报错）
os.environ.setdefault("LLM_API_KEY", "test-key-for-unit-tests")
os.environ.setdefault("LLM_BASE_URL", "https://api.deepseek.com")
os.environ.setdefault("LLM_MODEL", "deepseek-chat")


def make_mock_llm(response: str = "这是测试回复"):
    """创建 mock LLM，invoke 返回固定 AIMessage。"""
    mock = MagicMock()
    mock.invoke.return_value = AIMessage(content=response)
    return mock


@pytest.fixture
def mock_llm():
    return make_mock_llm()
