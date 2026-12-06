<div align="center">

# 🎯 Smart Assistant

**一个基于 LangGraph 多智能体编排的智能问答与写作助手**

集 RAG 知识库问答、意图路由、智能写作、长期记忆、会话管理于一体的全栈 AI 应用

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-0.2+-1C3C3C)](https://www.langchain.com/langgraph)
[![Vue](https://img.shields.io/badge/Vue-3.5+-4FC08D?logo=vue.js&logoColor=white)](https://vuejs.org/)
[![Vite](https://img.shields.io/badge/Vite-6-646CFF?logo=vite&logoColor=white)](https://vitejs.dev/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](#-license)

</div>

---

## 📖 简介

Smart Assistant 是一个面向生产的多服务 AI 助手系统。它通过 **LangGraph** 编排多个智能体，能够自动判断用户意图并路由到对应的处理分支：

- **知识库问答** —— 基于 RAG（检索增强生成），从上传的文档中检索并生成带引用的回答
- **智能写作** —— 多步骤写作工作流，大纲生成后暂停等待用户确认，再撰写正文
- **普通对话** —— 闲聊、咨询等直接由 LLM 回答
- **兜底搜索** —— 知识库无法回答时自动降级到网络搜索

系统支持跨会话的**长期记忆**（记住用户偏好）、对话历史**自动摘要**、以及多会话**管理**（新建/切换/删除）。

---

## ✨ 特性

| 特性 | 说明 |
|------|------|
| 🧠 **多智能体编排** | LangGraph 条件路由，知识/写作/对话三路分发 |
| 📚 **混合检索 RAG** | 向量检索（ChromaDB）+ BM25 词法检索融合，支持本地/在线 embedding |
| 🛡️ **质量守卫** | 检索质量差时自动降级到 Tavily 网络搜索 |
| ✍️ **人机协作写作** | 写作子图 + `interrupt` 暂停，用户确认大纲后继续 |
| 💾 **持久化记忆** | Postgres checkpointer（多轮）+ Postgres store（长期记忆）|
| 🗂️ **文档注册表** | Redis 维护文档清单，避免目录扫描 |
| 🔐 **JWT 鉴权** | argon2 密码哈希 + Bearer Token |
| 💬 **流式响应** | SSE 逐字输出，支持写作大纲确认交互 |
| 🎨 **现代前端** | Vue3 + Vite6 + Element Plus + Tailwind4 |

---

## 🏗️ 架构

```
┌──────────────────────────────────────────────────────────────┐
│                  chat-ai-ui-main  (Vue3 :5173)                │
└───────────────────────────┬──────────────────────────────────┘
                            │ HTTP / SSE
┌───────────────────────────▼──────────────────────────────────┐
│                    main_service  (FastAPI :8000)              │
│              JWT 鉴权 · 会话管理 · 对外网关                     │
└──────┬────────────────────────────────────┬───────────────────┘
       │ langgraph-sdk / HTTP               │ HTTP REST
┌──────▼─────────────────────────┐  ┌───────▼───────────────────┐
│  langgraph_service (:2024)     │  │  rag_api_service (:8011)   │
│  intent_router                 │  │  文档摄取 · 混合检索        │
│  ├─ knowledge_agent ──┐        │  │  ChromaDB + BM25           │
│  ├─ writing_workflow  │        │  │  /api/docs/*               │
│  └─ chat_agent        │        │  └────────────────────────────┘
│  knowledge_guard      │        │            ▲
│  fallback_search      │        │            │ HTTP
└───────┬───────────────┘        │  ┌─────────┴─────────────────┐
        │ MCP over HTTP          │  │  mcp_service (:8010)       │
        └────────────────────────┼──▶  query_rag (FastMCP)      │
                                 │  └────────────────────────────┘

持久化：PostgreSQL（checkpoint · store · 业务库）  Redis（文档注册表）
```

---

## 🧱 技术栈

**后端**
- Python 3.11 · [uv](https://github.com/astral-sh/uv) 包管理
- FastAPI · Uvicorn
- LangGraph · LangMem · LangChain
- LlamaIndex · ChromaDB · BM25 · PyMuPDF
- SQLAlchemy · PostgreSQL（psycopg）· Redis
- FastMCP · PyJWT · pwdlib[argon2]

**前端**
- Vue 3 · TypeScript · Vite 6
- Element Plus · Tailwind CSS 4
- Pinia · Vue Router · Axios

---

## 🚀 快速开始

### 前置要求

| 依赖 | 版本 | 说明 |
|------|------|------|
| Python | 3.11+ | |
| [uv](https://github.com/astral-sh/uv) | latest | Python 包管理 |
| Node.js | 18+ | 前端构建 |
| PostgreSQL | 14+ | checkpointer / 长期记忆 / 业务库 |
| Redis | 6+ | 文档注册表 |

### 1. 克隆与配置

```bash
git clone <your-repo-url> smart_assistant
cd smart_assistant

# 复制配置模板并填写
cp .env.example .env
```

编辑 `.env`，至少填写模型密钥与数据库连接：

```dotenv
# 模型 API（OpenAI 兼容接口）
DASHSCOPE_API_KEY=sk-xxxxxxxx
DASHSCOPE_BASE_URL=https://api.tokenrouter.com/v1
DASHSCOPE_MODEL=deepseek/deepseek-v4.1-flash-1017-free

# PostgreSQL
POSTGRES_URL=postgresql+psycopg://postgres:123456@127.0.0.1:5432/langgraph_agents
POSTGRES_URI_CUSTOM=postgresql://postgres:123456@127.0.0.1:5432/langgraph_agents?sslmode=disable

# Redis
REDIS_HOST=127.0.0.1
REDIS_PORT=6379
```

> 💡 embedding 二选一：配 `EMBEDDING_MODEL_PATH` 用本地模型（如 bge-small-zh），或配 `EMBEDDING_MODEL` 用在线 DashScope embedding。

### 2. 安装依赖

```bash
# 各 Python 服务独立虚拟环境
uv sync --python 3.11 --project main_service
uv sync --python 3.11 --project mcp_service
uv sync --python 3.11 --project rag_api_service
uv sync --python 3.11 --project langgraph_service

# 前端
cd chat-ai-ui-main && npm install && cd ..
```

### 3. 启动

**方式 A：一键启动（Windows PowerShell）**

```powershell
.\start_all.ps1
```

**方式 B：手动按序启动（每个开一个终端）**

```bash
uv run --project rag_api_service python rag_api_service/run.py      # :8011
uv run --project mcp_service python mcp_service/run.py              # :8010
uv run --project langgraph_service python langgraph_service/run.py  # :2024
uv run --project main_service python main_service/run.py            # :8000
cd chat-ai-ui-main && npm run dev                                   # :5173
```

> ⚠️ 启动顺序：**rag → mcp → langgraph → main → 前端**

### 4. 访问

打开浏览器访问 **http://localhost:5173**

默认管理员账号：**`root` / `admin123`**（首次启动自动创建）

---

## 📖 使用说明

1. **登录** —— 使用默认账号或注册新账号。
2. **文档管理** —— 上传 PDF / TXT / MD 文档构建知识库。
3. **对话**
   - 问文档相关问题 → 自动走 RAG 知识库，返回带引用回答
   - 问文档外问题 → 自动降级到网络搜索
   - 说"写一篇关于 XX 的文章" → 进入写作流程，确认大纲后生成正文
4. **会话管理** —— 左侧边栏新建/切换/删除会话，切换时自动加载历史。
5. **长期记忆** —— 告诉助手"记住我喜欢蓝色"，之后在任何新会话中它都能回忆。

---

## 📁 项目结构

```
smart_assistant/
├── main_service/            # 对外网关（FastAPI :8000）
│   ├── app/
│   │   ├── routers/         # users · chat · conversations · documents
│   │   ├── services/        # auth · langgraph 客户端 · rag 客户端
│   │   └── schemas.py
│   ├── db.py · models.py    # SQLAlchemy（Postgres）
│   └── run.py
├── mcp_service/             # MCP 代理（:8010）
│   ├── mcp_server.py        # FastMCP query_rag 工具
│   └── run.py
├── rag_api_service/         # RAG 核心（:8011）
│   ├── core/                # ingestion · workflow · embeddings · pdf_parser · redis_store
│   ├── rest_api.py          # /api/docs/*
│   ├── file/                # 数据目录（chroma_db · documents ...）
│   └── run.py
├── langgraph_service/       # 多智能体编排（:2024）
│   ├── my_agent/
│   │   ├── agent.py         # 图构建
│   │   ├── utils/           # state · nodes
│   │   ├── writing_subgraph/# 写作子图
│   │   ├── memory.py        # 长期记忆工具
│   │   └── runtime.py       # Postgres checkpointer / store
│   ├── app/api/chat.py      # /api/chat · stream · resume · history
│   └── run.py
├── chat-ai-ui-main/         # 前端（Vue3 :5173）
│   └── src/                 # api · views · stores · router
├── start_all.ps1            # 一键启动
├── stop_all.ps1             # 一键停止
├── .env.example             # 配置模板
└── IMPLEMENTATION.md        # 分阶段实现记录
```

---

## 🔌 API 概览

### main_service (:8000)

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/users/register` | 注册 |
| POST | `/users/login` | 登录（返回 JWT） |
| GET | `/users/me` | 当前用户 |
| POST | `/api/chat` | 非流式对话 |
| POST | `/api/chat/stream` | 流式对话（SSE） |
| POST | `/api/chat/resume` | 恢复写作 interrupt |
| GET/POST | `/api/conversations` | 会话列表 / 新建 |
| PATCH/DELETE | `/api/conversations/{id}` | 重命名 / 删除 |
| GET | `/api/conversations/{id}/messages` | 会话历史 |
| POST | `/api/docs/upload` | 上传文档 |
| GET | `/api/docs/documents` | 文档列表 |
| DELETE | `/api/docs/documents/{id}` | 删除文档 |
| POST | `/api/docs/reset` | 重置知识库 |

### rag_api_service (:8011)
`/api/docs/*`（upload / documents / chunks / query / reset / config）

### langgraph_service (:2024)
`/api/chat`、`/api/chat/stream`、`/api/chat/resume`、`/api/chat/history`

---

## ⚙️ 配置项

完整配置见 [`.env.example`](.env.example)。关键项：

| 变量 | 必填 | 说明 |
|------|------|------|
| `DASHSCOPE_API_KEY` | ✅ | 模型 API 密钥 |
| `DASHSCOPE_BASE_URL` | ✅ | OpenAI 兼容接口地址 |
| `DASHSCOPE_MODEL` | ✅ | 模型名 |
| `POSTGRES_URL` | ✅ | SQLAlchemy 连接串（`+psycopg`） |
| `POSTGRES_URI_CUSTOM` | ✅ | psycopg 纯协议连接串（LangGraph 用） |
| `REDIS_HOST` / `REDIS_PORT` | ✅ | Redis 地址 |
| `EMBEDDING_MODEL_PATH` | ⬜ | 本地 embedding 模型路径 |
| `EMBEDDING_MODEL` | ⬜ | 在线 embedding 模型名（默认 `text-embedding-v1`） |
| `TAVILY_API_KEY` | ⬜ | 兜底网络搜索（无则降级常识回答） |
| `JWT_SECRET_KEY` | ⬜ | 生产环境务必修改 |

---

## ❓ 常见问题

**Q：`curl` 在 PowerShell 报参数错误？**
用 `curl.exe`（PowerShell 的 `curl` 是 `Invoke-WebRequest` 别名）。

**Q：上传文档后查询返回"未找到相关信息"？**
检查 embedding 模型是否可用（本地路径或在线模型名）；首次请求会加载本地模型，较慢。

**Q：写作确认后长时间无响应？**
写作会生成完整长文（约 2-3 分钟），请耐心等待；已限制最多 2 轮修订避免无限循环。

**Q：Windows 下 langgraph 启动报事件循环错误？**
已在 `run.py` 内置 `WindowsSelectorEventLoopPolicy`；如仍报错请确认 Python 版本 ≥ 3.11。

**Q：需要 PostgreSQL 里的表吗？**
无需手动建表：langgraph 启动时 `setup()` 建 checkpoint/store 表，main_service 启动时 `create_all()` 建业务表。

---

## 📚 开发记录

各阶段的目标、遇到问题与解决方案、验证方法、验收标准详见 **[IMPLEMENTATION.md](IMPLEMENTATION.md)**。

---

## 🤝 贡献

欢迎提 Issue 与 Pull Request。

1. Fork 本仓库
2. 创建特性分支 `git checkout -b feature/xxx`
3. 提交改动 `git commit -m "feat: xxx"`
4. 推送 `git push origin feature/xxx`
5. 发起 Pull Request

---

## 📜 License

本项目基于 [MIT License](LICENSE) 开源。

---

<div align="center">

**如果这个项目对你有帮助，欢迎点个 ⭐ Star！**

</div>
