"""应用配置。"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    llm_base_url: str = "https://api.deepseek.com"
    llm_api_key: str = ""
    llm_model: str = "deepseek-chat"

    app_host: str = "0.0.0.0"
    app_port: int = 8002
    log_level: str = "info"

    temperature: float = 0.3
    max_tokens: int = 2048

    mcp_math_server: str = ""
    mcp_file_server: str = ""
    mcp_db_server: str = ""
    mcp_file_workspace: str = "./data/mcp_workspace"

    def get_mcp_server_path(self, server_name: str) -> str:
        """获取 MCP Server 脚本的绝对路径。"""
        # 优先使用环境变量配置的路径
        env_path = getattr(self, f"mcp_{server_name}_server", "")
        if env_path:
            return env_path

        # 默认：根据包名自动定位
        mapping = {
            "math": "mcp_servers/math_server.py",
            "file": "mcp_servers/file_server.py",
            "db": "mcp_servers/db_server.py",
        }
        rel = mapping.get(server_name)
        if not rel:
            raise ValueError(f"未知 MCP Server: {server_name}")

        # 包安装后用 importlib 定位，开发时用相对路径
        try:
            import ai_agent_langgraph_mcp as pkg

            base = Path(pkg.__file__).parent
            candidate = base / rel
            if candidate.exists():
                return str(candidate)
        except ImportError:
            pass

        # fallback: src 布局
        return str(Path(__file__).parent / rel)


@lru_cache
def get_settings() -> Settings:
    return Settings()
