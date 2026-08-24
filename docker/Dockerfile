FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim
WORKDIR /app
COPY pyproject.toml README.md ./
RUN uv pip install --system --no-cache-dir \
    "fastapi>=0.115.0" "uvicorn[standard]>=0.30.0" \
    "pydantic>=2.9.0" "pydantic-settings>=2.5.0" \
    "langchain>=0.3.0" "langchain-core>=0.3.0" "langchain-openai>=0.2.0" \
    "langgraph>=0.2.50" "mcp>=1.0.0" "langchain-mcp-adapters>=0.1.0" \
    "httpx>=0.27.0" "rich>=13.8.0"
COPY src/ ./src/
COPY data/ ./data/
RUN uv pip install --system --no-cache-dir -e .
EXPOSE 8002
CMD ["uvicorn", "ai_agent_langgraph_mcp.main:app", "--host", "0.0.0.0", "--port", "8002"]
