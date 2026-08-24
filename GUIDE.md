# W5+W6 实战项目：LangGraph 高级特性 + MCP 协议

> 对应 20 周计划第 5-6 周
> - **W5**：LangGraph 高级——Checkpointer 持久化、Human-in-the-Loop、子图、流式输出
> - **W6**：MCP 协议——MCP Server 开发、MCP Client、LangGraph Agent 集成 MCP 工具

---

## 目录

1. [环境搭建](#1-环境搭建)
2. [项目结构](#2-项目结构)
3. [W5 学习路径](#3-w5-学习路径)
4. [W6 学习路径](#4-w6-学习路径)
5. [运行示例](#5-运行示例)
6. [FastAPI 服务](#6-fastapi-服务)
7. [核心概念速查](#7-核心概念速查)
8. [课后练习](#8-课后练习)
9. [常见问题](#9-常见问题)

---

## 1. 环境搭建

### 1.1 本地环境（推荐 Python 3.11+）

```bash
# 1. 解压并进入项目
unzip ai-agent-langgraph-mcp.zip
cd ai-agent-langgraph-mcp

# 2. 创建虚拟环境
python3.12 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# 3. 安装依赖
pip install -e ".[dev]"
# 如果 hatchling 版本问题导致 -e 安装失败，用：
# pip install fastapi uvicorn pydantic pydantic-settings langchain langchain-core \
#     langchain-openai langgraph mcp langchain-mcp-adapters httpx python-dotenv rich
# pip install pytest pytest-asyncio

# 4. 配置环境变量
cp .env.example .env
# 编辑 .env，填入你的 LLM API Key
```

### 1.2 云平台：GitHub Codespaces

1. 将项目推送到 GitHub 仓库
2. 在仓库页面点击 **Code → Codespaces → Create codespace**
3. 项目自带 `.devcontainer/devcontainer.json`，会自动安装依赖
4. 在终端中 `cp .env.example .env` 并填入 API Key

### 1.3 Docker

```bash
docker build -f docker/Dockerfile -t ai-agent-mcp .
docker run -p 8002:8002 -e LLM_API_KEY=your-key ai-agent-mcp
```

### 1.4 API Key 配置

在 `.env` 中配置：

```env
LLM_BASE_URL=https://api.deepseek.com
LLM_API_KEY=sk-your-deepseek-key
LLM_MODEL=deepseek-chat
```

- **DeepSeek**（推荐）：https://platform.deepseek.com/ ，充值 10 元够用很久
- 也可以用任何 OpenAI 兼容的 API（硅基流动、OpenRouter、Kimi 等）

### 1.5 验证安装

```bash
# 运行全部测试（不需要 API Key，31 个测试）
PYTHONPATH=src python3.12 -m pytest -v

# 验证 MCP Server 可以启动（会等待 stdio 输入，按 Ctrl+C 退出）
python3.12 -m ai_agent_langgraph_mcp.mcp_servers.math_server
```

---

## 2. 项目结构

```
ai-agent-langgraph-mcp/
├── src/ai_agent_langgraph_mcp/
│   ├── graph/                          # W5: LangGraph 高级
│   │   ├── simple_checkpoint.py        #   Checkpointer 持久化 + 多轮记忆
│   │   ├── hitl_graph.py               #   Human-in-the-Loop 审批工作流
│   │   ├── subgraph.py                 #   子图：规划→写作→审查
│   │   └── streaming_graph.py          #   流式输出（token 级 + 节点级）
│   ├── mcp_servers/                    # W6: MCP Server
│   │   ├── math_server.py              #   数学计算工具（3 个工具）
│   │   ├── file_server.py              #   文件操作工具（5 个工具，沙箱安全）
│   │   └── db_server.py                #   SQLite 查询工具（3 个工具，只读）
│   ├── mcp_client/
│   │   └── mcp_agent.py                # MCP Client + LangGraph Agent 集成
│   ├── api/                            # FastAPI 路由
│   ├── models/schemas.py               # Pydantic 数据模型
│   ├── config.py                       # 配置管理
│   ├── llm.py                          # LLM 单例
│   └── main.py                         # FastAPI 入口（端口 8002）
├── examples/                           # 7 个示例脚本
├── tests/                              # 31 个单元测试
├── data/                               # 运行时数据（DB、文件沙箱）
└── GUIDE.md
```

---

## 3. W5 学习路径

### 3.1 Checkpointer 持久化（第 1-2 天）

**核心问题**：W3/W4 的 Agent 每次调用都是无状态的，怎么记住对话历史？

**答案**：Checkpointer 在每个节点执行后自动保存状态快照。

```python
from langgraph.checkpoint.memory import MemorySaver

graph = graph_builder.compile(checkpointer=MemorySaver())

# 用 thread_id 隔离不同会话
config = {"configurable": {"thread_id": "user-123"}}
graph.invoke({"messages": [HumanMessage(content="我叫 Alice")]}, config=config)
graph.invoke({"messages": [HumanMessage(content="我叫什么？")]}, config=config)
# AI 能回答 "你叫 Alice"，因为历史从 checkpoint 恢复
```

**关键概念**：
| 概念 | 说明 |
|------|------|
| Checkpointer | 状态持久化接口，每个节点后自动保存 |
| thread_id | 会话隔离键，相同 ID 共享状态 |
| MemorySaver | 内存存储（开发用），进程重启丢失 |
| SqliteSaver / PostgresSaver | 持久化存储（生产用） |
| get_state_history | 获取检查点历史，可回溯/分叉 |

**动手**：运行 `python examples/01_checkpoint_memory.py`

### 3.2 Human-in-the-Loop（第 3-4 天）

**核心问题**：Agent 要执行高风险操作（发邮件、删数据、付款），怎么让人确认？

**答案**：`interrupt()` 在节点中暂停，等人审批后用 `Command(resume=...)` 恢复。

```python
from langgraph.types import interrupt, Command

def review_node(state):
    # 暂停，把草稿发给人
    approval = interrupt({"draft": state["draft"], "message": "请审批"})
    # 人审批后，approval 就是 resume 传入的数据
    return {"approved": approval["approved"]}

# 第一次调用 → 在 review 节点中断
result = graph.ainvoke(inputs, config=config)
# 检查中断状态
state = graph.get_state(config)
# 审批后恢复
graph.ainvoke(Command(resume={"approved": True}), config=config)
```

**适用场景**：
- 内容审核（AI 生成 → 人确认 → 发布）
- 高风险操作（删除、发送、付款前确认）
- 人工编辑（人修改 AI 输出后继续）

**动手**：运行 `python examples/02_human_in_the_loop.py`

### 3.3 子图 Subgraph（第 5 天）

**核心问题**：工作流越来越复杂，一个图几十个节点怎么维护？

**答案**：把相关节点组合成子图，子图独立编译、可复用、可单独测试。

```python
# 子图独立编译
planner = build_planner_graph().compile()
writer = build_writer_graph().compile()

# 父图把编译后的子图作为节点
parent = StateGraph(ParentState)
parent.add_node("planner", planner)
parent.add_node("writer", writer)
```

**本项目的子图架构**：
```
START → planner(子图) → writer(子图) → reviewer(子图) → END
         生成大纲        写初稿          审查+终稿
```

**动手**：运行 `python examples/03_subgraph.py`

### 3.4 流式输出（第 6-7 天）

两种流式模式：

```python
# 1. Token 级别（逐字输出，ChatGPT 效果）
async for event in graph.astream_events(inputs, version="v2"):
    if event["event"] == "on_chat_model_stream":
        yield event["data"]["chunk"].content

# 2. 节点级别（展示执行进度）
async for chunk in graph.astream(inputs, stream_mode="updates"):
    for node_name, output in chunk.items():
        print(f"节点 {node_name} 完成")
```

**动手**：运行 `python examples/04_streaming.py`

---

## 4. W6 学习路径

### 4.1 什么是 MCP（第 1 天）

**MCP（Model Context Protocol）** 是 Anthropic 提出的开放协议，标准化 LLM 应用与外部工具/数据源的连接方式。

**为什么重要**：
- MCP 之前：每个工具都要写一套集成代码，N 个 Agent × M 个工具 = N×M 适配
- MCP 之后：工具实现为 MCP Server，任何支持 MCP 的 Agent 都能直接用
- 类比：MCP 之于 AI Agent = HTTP 之于 Web 服务 / LSP 之于 IDE

**架构**：
```
┌─────────────┐     stdio/SSE/HTTP     ┌─────────────┐
│  MCP Client │ ◄──────────────────────► │ MCP Server │
│  (Agent)    │                          │  (工具)     │
└─────────────┘                          └─────────────┘
     可以同时连接多个 Server
```

### 4.2 开发 MCP Server（第 2-3 天）

用 FastMCP 开发 Server 极其简单：

```python
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("my-tools")

@mcp.tool()
def my_tool(param: str) -> str:
    """工具描述（LLM 根据这个决定是否调用）"""
    return f"结果: {param}"

if __name__ == "__main__":
    mcp.run(transport="stdio")  # stdio 通信
```

**本项目提供 3 个 MCP Server**：

| Server | 工具 | 说明 |
|--------|------|------|
| math_server | calculate, prime_check, statistics | 数学计算，含输入安全过滤 |
| file_server | list_files, read_file, write_file, append_file, file_info | 文件操作，沙箱限制防路径遍历 |
| db_server | list_tables, describe_table, run_query | SQLite 查询，只读 SELECT，含示例数据 |

**安全设计要点**（面试加分项）：
- 文件 Server：所有操作限制在沙箱目录，`resolve()` 后检查路径前缀
- DB Server：只允许 SELECT，正则过滤危险关键字，限制返回行数
- Math Server：白名单字符过滤，禁止任意代码执行

**动手**：运行 `python examples/05_mcp_server.py`（直接测试工具函数）

### 4.3 MCP Client + LangGraph 集成（第 4-5 天）

```python
from langchain_mcp_adapters.client import MultiServerMCPClient

# 配置多个 MCP Server
client = MultiServerMCPClient({
    "math": {
        "command": "python",
        "args": ["mcp_servers/math_server.py"],
        "transport": "stdio",
    },
    "db": { ... },
})

# 获取所有工具（自动转换为 LangChain Tool）
tools = await client.get_tools()

# 直接给 LangGraph Agent 用
agent = create_agent(llm, tools)
result = await agent.ainvoke({"messages": [("user", "计算 sqrt(144)")]})
```

**关键理解**：
- MCP Server 是**独立进程**，Client 通过 stdio 启动并通信
- 工具可以用**任何语言**写（Python/Node/Go/Java），Agent 不关心
- `MultiServerMCPClient` 可以同时连接多个 Server，工具统一暴露
- 这是企业级 Agent 工具治理的标准方案

**动手**：
- `python examples/06_mcp_client_agent.py`（单 Server Agent）
- `python examples/07_mcp_multi_server.py`（多 Server 协作）

### 4.4 MCP 生态认知（第 6-7 天）

- **MCP Server 市场**：Smithery、Glama、mcp.so 等已有数千个开源 Server
- **传输方式**：stdio（本地子进程）、SSE/HTTP（远程服务）
- **A2A（Agent-to-Agent）**：Google 推出的 Agent 间通信协议，与 MCP 互补
- **生产部署**：MCP Server 可独立部署为 HTTP 服务，多个 Agent 共享

---

## 5. 运行示例

按顺序运行，每个示例都有详细输出和注释：

```bash
# 不需要 API Key（直接测试工具函数）
python examples/05_mcp_server.py

# 需要 API Key（会调用 LLM）
python examples/01_checkpoint_memory.py    # 持久化记忆
python examples/02_human_in_the_loop.py    # 人工审批
python examples/03_subgraph.py             # 子图工作流
python examples/04_streaming.py            # 流式输出
python examples/06_mcp_client_agent.py     # MCP Agent
python examples/07_mcp_multi_server.py     # 多 Server 协作
```

---

## 6. FastAPI 服务

```bash
# 启动服务（端口 8002）
PYTHONPATH=src uvicorn ai_agent_langgraph_mcp.main:app --reload --port 8002
```

### API 端点

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/graph/chat` | 带记忆的对话 |
| GET | `/api/graph/history/{thread_id}` | 查看会话历史 |
| POST | `/api/graph/research` | 子图研究工作流 |
| POST | `/api/hitl/submit` | 提交审批（中断） |
| POST | `/api/hitl/approve` | 审批后恢复 |
| GET | `/api/hitl/status/{thread_id}` | 查看审批状态 |
| GET | `/api/mcp/tools?servers=math,file,db` | 列出 MCP 工具 |
| POST | `/api/mcp/agent` | 运行 MCP Agent |

### HITL 完整流程示例

```bash
# 1. 提交审批
curl -X POST http://localhost:8002/api/hitl/submit \
  -H "Content-Type: application/json" \
  -d '{"message":"起草元旦放假通知","thread_id":"approval-1"}'
# 返回 interrupted=true，包含草稿

# 2. 查看状态
curl http://localhost:8002/api/hitl/status/approval-1

# 3. 批准
curl -X POST http://localhost:8002/api/hitl/approve \
  -H "Content-Type: application/json" \
  -d '{"thread_id":"approval-1","approved":true}'

# 或拒绝
curl -X POST http://localhost:8002/api/hitl/approve \
  -H "Content-Type: application/json" \
  -d '{"thread_id":"approval-1","approved":false,"feedback":"请加入具体时间"}'
```

### MCP Agent 示例

```bash
# 列出所有可用工具
curl "http://localhost:8002/api/mcp/tools?servers=math,file,db"

# 让 Agent 用 MCP 工具解决问题
curl -X POST http://localhost:8002/api/mcp/agent \
  -H "Content-Type: application/json" \
  -d '{"message":"计算 2^10 并判断 97 是否为质数","servers":["math"]}'
```

---

## 7. 核心概念速查

### LangGraph 高级

```python
# Checkpointer
from langgraph.checkpoint.memory import MemorySaver
graph.compile(checkpointer=MemorySaver())
config = {"configurable": {"thread_id": "..."}}

# HITL
from langgraph.types import interrupt, Command
# 节点中：approval = interrupt({...})
# 恢复：graph.ainvoke(Command(resume={...}), config=config)

# 子图：编译后的图可以作为父图节点
parent.add_node("sub", compiled_subgraph)

# 流式
async for ev in graph.astream_events(inputs, version="v2"): ...
async for ch in graph.astream(inputs, stream_mode="updates"): ...
```

### MCP

```python
# Server
from mcp.server.fastmcp import FastMCP
mcp = FastMCP("name")
@mcp.tool()
def my_tool(x: str) -> str: ...
mcp.run(transport="stdio")

# Client
from langchain_mcp_adapters.client import MultiServerMCPClient
client = MultiServerMCPClient({"server1": {"command": "python", "args": [...], "transport": "stdio"}})
tools = await client.get_tools()
```

---

## 8. 课后练习

### W5 练习

1. **SqliteSaver 持久化**：把 MemorySaver 替换为 SqliteSaver，验证重启进程后对话历史仍在
2. **多轮审批**：修改 HITL 图，拒绝后回到 draft 节点重新生成（循环），最多重试 3 次
3. **并行子图**：用 `Send` API 实现多个研究子任务并行执行
4. **流式 SSE**：把 streaming_graph 接入 FastAPI 的 SSE（Server-Sent Events）端点

### W6 练习

1. **自定义 MCP Server**：开发一个"天气查询"MCP Server（用 wttr.in 免费 API）
2. **HTTP Transport**：把 MCP Server 改为 SSE/HTTP 传输，远程连接
3. **MCP + HITL 结合**：Agent 调用"发邮件"工具前，用 interrupt() 让人确认
4. **接入开源 MCP Server**：从 Smithery 找一个开源 Server（如 filesystem、github），用 MultiServerMCPClient 接入

### 面试准备

- 能解释 Checkpointer 的工作原理和生产选型
- 能画出 HITL 的状态流转图
- 能说清楚 MCP 解决了什么问题、与 Function Calling 的关系
- 能讨论 MCP Server 的安全设计（沙箱、权限、只读）

---

## 9. 常见问题

### Q: MCP Server 启动失败 / 找不到模块？

确保用正确的 Python 解释器。MCP Client 会用 `sys.executable` 启动子进程，如果你用 venv，确保在 venv 中运行。

### Q: 测试需要 API Key 吗？

不需要。31 个测试全部 mock 了 LLM 调用，MCP 工具直接测试函数。

### Q: MCP 和 Function Calling 是什么关系？

Function Calling 是 LLM 的能力（决定调哪个工具、传什么参数），MCP 是工具的通信协议（工具怎么暴露给 Agent）。两者配合：MCP 提供工具，LLM 通过 Function Calling 决定调用。

### Q: 生产环境 Checkpointer 怎么选？

- 开发/测试：MemorySaver
- 单机生产：SqliteSaver
- 分布式/高可用：PostgresSaver（langgraph-checkpoint-postgres）

### Q: MCP Server 只能本地运行吗？

不是。stdio 用于本地子进程，生产环境可以用 SSE 或 Streamable HTTP transport 部署为远程服务，多个 Agent 共享。
