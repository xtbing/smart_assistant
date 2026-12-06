# smart_assistant 分阶段实现记录

> 本文档记录从 MVP 到完整功能的分阶段实现过程，包括每阶段目标、遇到的问题与解决方案、验证方法与验收标准。
> 项目路径：`E:\ai_claude\smart_assistant`

---

## 项目概览

| 服务 | 端口 | 技术栈 | 职责 |
|------|------|--------|------|
| `main_service` | 8000 | FastAPI + SQLAlchemy + PyJWT | 对外网关、JWT 鉴权、会话管理、文档/聊天转发 |
| `mcp_service` | 8010 | FastMCP | MCP 工具代理（`query_rag`） |
| `rag_api_service` | 8011 | FastAPI + LlamaIndex + ChromaDB + BM25 | RAG 核心：文档摄取、混合检索、生成 |
| `langgraph_service` | 2024 | LangGraph + LangMem | 多智能体编排：意图路由、知识问答、写作、记忆 |
| `chat-ai-ui-main` | 5173 | Vue3 + Vite6 + Element Plus + Pinia | 前端 UI |

**外部依赖**：模型 API（OpenAI 兼容）、PostgreSQL（checkpointer + 长期记忆 + 业务库）、Redis（文档注册表）。

**分阶段状态**

| 阶段 | 主题 | 状态 |
|------|------|------|
| 0 | 基础设施与脚手架 | ✅ |
| 1 | MVP 纯对话链路 | ✅ |
| 2 | RAG 知识库问答 | ✅ |
| 3 | 意图路由 + 质量守卫 + 兜底搜索 | ✅ |
| 4 | 智能写作子图 + interrupt | ✅ |
| 5 | 记忆系统（短期摘要 + 长期记忆） | ✅ |
| 6 | 会话管理 | ✅ |
| 7 | 生产化打磨 | ✅ |
| 最终 | Postgres + Redis 持久化改造 | ✅ |

---

## 阶段 0 — 基础设施与依赖

### 目标
建立 4 个 Python 服务 + 1 个前端骨架，统一 `.env` 加载，提供 `/health` 探活。

### 遇到的问题与解决方案

| 问题 | 原因 | 解决方案 |
|------|------|----------|
| `langmem>=0.1` 依赖解析失败 | 该版本不存在（实际最新 0.0.30） | 改为 `langmem>=0.0.24` |
| PyCharm 生成的 `main.py` 占位文件 | 与 `run.py` 入口冲突、易混淆 | 删除各服务占位 `main.py`，统一用 `run.py` |
| Windows 上异步库兼容问题 | Psycopg 等异步库不兼容默认 ProactorEventLoop | `langgraph_service` 在导入前设置 `WindowsSelectorEventLoopPolicy` |

### 验证方法
1. 4 个服务分别 `uv run python run.py` 启动。
2. `curl http://127.0.0.1:<port>/api/health`。
3. 前端 `npm install` + `npm run build`。
4. 前端 dev 代理：`http://localhost:5173/api/health`。

### 验收标准
- 4 个服务 `/health` 均返回 `{"status":"ok"}`。
- 前端 `vue-tsc` 类型检查 + Vite 打包通过。
- Vite 代理能正确转发 `/api`、`/users` 到 main_service 并返回。

---

## 阶段 1 — MVP 纯对话链路

### 目标
`登录 → 提问 → LLM 回答（多轮）`，不涉及 RAG/写作/多 Agent。

### 实现要点
- langgraph 最小图 `START → chat_agent → END`，`MemorySaver` 内存 checkpointer。
- main_service：SQLAlchemy 用户表 + JWT（argon2）+ `/users/*`、`/api/chat`。
- 前端：登录页 + 流式聊天页（`fetch` + `ReadableStream` 解析 SSE）。

### 遇到的问题与解决方案

| 问题 | 原因 | 解决方案 |
|------|------|----------|
| PostgreSQL 未运行 | 当时未配 Postgres | checkpointer 用 `MemorySaver`；main 数据库回退到 SQLite |
| `/api/chat` 返回 404 | 路由 `prefix="/api/chat"` + 路由 `/chat` 叠加成 `/api/chat/chat` | 前缀改为 `/api` |
| 前端 build 报错 | `chat.ts` 递归 `read()` 缺返回类型注解 | 加 `Promise<{thread_id}>` 显式返回类型 |
| `ChatView` 编译错误 | `const sending = ref(false-place;` 笔误 | 修正为 `ref(false)` |
| 流式首帧出现 "chat"/"writing" | （阶段3暴露）intent_router 的 LLM 输出被当作 token 流出 | 阶段3 统一过滤（见阶段3） |

### 验证方法
```bash
# 注册 / 登录
curl.exe -X POST http://127.0.0.1:8000/users/register -H "Content-Type: application/json" -d '{"username":"alice","password":"secret123"}'
# 登录拿 token 后聊天
curl.exe -X POST http://127.0.0.1:8000/api/chat -H "Authorization: Bearer <token>" -H "Content-Type: application/json" -d '{"message":"你好"}'
```

### 验收标准
- 注册/登录返回 JWT。
- 带 token 的 `/api/chat` 到达 langgraph 并返回回答。
- 流式接口返回 `thread_id → delta → done` 事件序列。
- 同 thread 连续提问，模型能引用上文。

---

## 阶段 2 — RAG 知识库问答

### 目标
`上传文档 → 检索 → 带引用回答`。

### 实现要点
- `rag_api_service`：`pdf_parser`（PDF/TXT/MD）→ 分块 → embedding → ChromaDB → 混合检索（向量 + BM25）→ LLM 生成带 sources。
- `mcp_service`：FastMCP `query_rag` 工具，HTTP 转发 rag。
- langgraph：`intent_router → knowledge_agent`，knowledge_agent 调 rag。
- 前端：文档管理页（上传/列表/删除）+ 聊天引用。

### 遇到的问题与解决方案

| 问题 | 原因 | 解决方案 |
|------|------|----------|
| `llama_index.vector_stores.chroma` 不存在 | 核心包不含 Chroma 集成 | 装 `llama-index-vector-stores-chroma`、`llama-index-retrievers-bm25` |
| `text-embedding-v3` 不在 LlamaIndex 枚举 | LlamaIndex OpenAI embedding 只认固定枚举 | 自定义 `DashScopeEmbedding(BaseEmbedding)`，用 openai SDK 直连 |
| BaseEmbedding 抽象方法缺失 | 未实现 `_aget_*` 异步方法 | 补全 `_aget_text_embedding` 等 |
| ChromaDB `delete(where={})` 报错 | 新版不接受空 where | 改为 `delete_collection` + 重建 |
| embedding 模型 404（账号未开通） | 该账号无 text-embedding-v3 权限 | `EMBEDDING_MODEL` 可配置 + 支持本地模型路径 `EMBEDDING_MODEL_PATH` |
| **NLTK `PermissionError: pathsec.open`（硬链接）** | LlamaIndex 分块依赖 nltk punkt，新版 nltk 有安全检查 | **手写字符分块 `_split_text`**，彻底绕开 nltk |
| LlamaIndex OpenAI LLM 白名单拒绝 `agnes-3.0-flash` | 该 LLM 类有模型白名单校验 | 改回使用中，最终用户切换到支持任意模型名的提供商 |
| `fastmcp` 导入失败 | mcp 2.x 将 FastMCP 改名 | 用 `from fastmcp import FastMCP` |
| PowerShell `curl` 是别名 | `-H`/`-d` 不识别 | 用 `curl.exe` 或 `Invoke-RestMethod` |

### 验证方法
```bash
# 上传
curl.exe -X POST http://127.0.0.1:8011/api/docs/upload -F "files=@test.txt"
# 文档列表
curl.exe http://127.0.0.1:8011/api/docs/documents
# 查询
curl.exe -X POST http://127.0.0.1:8011/api/docs/query -H "Content-Type: application/json" -d '{"query":"什么是RAG"}'
```

### 验收标准
- 上传返回 `status=success` 且 chunk 数 ≥ 1。
- 文档列表包含新文档。
- 查询返回 `answer` 非空且与文档相关，`sources` 非空（带引用）。

---

## 阶段 3 — 意图路由 + 质量守卫 + 兜底搜索

### 目标
系统自动判断走 知识库 / 写作 / 对话，知识库质量差时降级到网络搜索。

### 实现要点
- `intent_router`：LLM 判断 `knowledge / writing / chat`。
- `knowledge_guard`：sources 为空或含失败标记 → `fallback_search`；否则 `finalize`。
- `fallback_search_agent`：有 `TAVILY_API_KEY` 用 Tavily 网络搜索，否则降级 LLM 常识回答。

### 图结构
```
START → summarize → intent_router → (knowledge_agent | writing_workflow | chat_agent)
  knowledge_agent → knowledge_guard → (fallback_search | finalize)
  fallback_search → finalize
  writing_workflow → finalize
  chat_agent → finalize
```

### 遇到的问题与解决方案

| 问题 | 原因 | 解决方案 |
|------|------|----------|
| 流式回答先出现 "writing"/"chat" | intent_router 的 LLM 判断 token 被 `stream_mode="messages"` 捕获 | 按 chunk metadata 的 `langgraph_node` 过滤，只发回答节点 |
| `TavilySearch` 无 `search` 方法 | 它是 LangChain BaseTool | 改用 `tool.invoke(query)` |
| 中文 `Contains('参考资料')` 误判 False | PowerShell 控制台 GBK 显示乱码 | 改用 Python 侧验证（实际为 True） |

### 验证方法
- 知识库有：问文档内容 → 走 knowledge_agent，回答带"参考资料"。
- 知识库无：问无关问题 → guard 触发 fallback（Tavily 搜索）。
- 闲聊：问"你好" → 走 chat_agent（不带引用）。

### 验收标准
- 三类意图路由正确。
- 知识库命中带引用；未命中触发兜底。
- 流式不泄漏内部意图 token。

---

## 阶段 4 — 智能写作子图 + interrupt 人机交互

### 目标
写作意图走独立子图，大纲生成后暂停请求用户确认，确认后写正文。

### 实现要点
- `writing_subgraph`：`understand → outline(interrupt) → draft → review → (draft|format_output)`。
- 子图作为主图节点嵌入，`interrupt()` 传播到主图。
- `/api/chat/resume` 用 `Command(resume=...)` 恢复。

### 遇到的问题与解决方案

| 问题 | 原因 | 解决方案 |
|------|------|----------|
| 前端只显示 "writing" 后无反应 | ①意图 token 被流出 ②流式端点不产出 interrupt（大纲）③前端无 interrupt 处理 ④main 缺 resume 转发 | 流式过滤意图节点 + 发 `interrupt` 事件（带大纲）+ main 加 `/api/chat/resume` + 前端大纲确认 UI |
| 大纲取不到 | interrupt payload 在 `state.interrupts[0].value`，不在 `state.values` | 从 `state.interrupts[0].value` 提取 |
| 子图用独立 thread 无法恢复 | writing_workflow 内部另起 thread | 将写作子图**作为主图节点嵌入**，共享 checkpointer |
| **"确认失败"** | ①review 不通过无限回 draft 重写 ②前端 axios 30s 超时 ③main httpx 180s 超时 | `revise_count` 上限 2 次强制输出 + resume timeout 600s + 前端 600s |

### 验证方法
```python
# 1. 写作 -> 大纲 interrupt
POST /api/chat {"message":"写一篇介绍Python的文章"}
# 2. resume 确认 -> 成稿
POST /api/chat/resume {"message":"确认，继续"}
```

### 验收标准
- 写作请求返回大纲且 `interrupted=True`。
- resume 后返回完整成稿（实测 2500+ 字，耗时约 148s）。
- 普通对话/知识库不受影响。

---

## 阶段 5 — 记忆系统

### 目标
短期：历史消息自动摘要；长期：跨会话记忆（用户偏好）。

### 实现要点
- **短期**：`summarize` 节点，消息 > 12 条时压缩成摘要；`chat_agent` 用摘要 + 最近 8 条。
- **长期**：langmem `manage_memory`/`search_memory` 工具，namespace `("memories","{user_id}")`，chat_agent 内工具调用循环。
- **隔离**：`thread_id`（会话级，uuid5(username:conversation)）vs `user_id`（用户级，uuid5(user:username)）。

### 遇到的问题与解决方案

| 问题 | 原因 | 解决方案 |
|------|------|----------|
| 长期记忆初始无持久化 | 当时 Postgres 不可用 | 先用 InMemoryStore（后阶段改 Postgres），核心逻辑先验证 |
| `SummarizationNode` 集成复杂 | langmem 摘要节点需特定 state schema | 自写 `summarize` 节点，可控且稳定 |
| 记忆跨会话不共享 | 用 thread_id 作 user_id 导致不同会话隔离 | 新增 `_user_id_for(username)` 用户级 ID，main 层传入 |

### 验证方法
1. 会话A："请记住我最喜欢的颜色是蓝色"。
2. 会话B（不同 conversation_id）："我最喜欢什么颜色？"。
3. 长对话（>12 条）后检查摘要生效。

### 验收标准
- 会话B 能召回会话A 记录的偏好。
- 长对话触发摘要，`chat_agent` 使用摘要 + 滑动窗口。

---

## 阶段 6 — 会话管理

### 目标
会话列表、新建、切换（加载历史）、删除、重命名。

### 实现要点
- main_service `ConversationModel` 表 + `/api/conversations` CRUD。
- langgraph `GET/DELETE /api/chat/history`（取/删 thread 状态）。
- 发消息时自动 upsert 会话记录。
- 前端左侧会话侧边栏。

### 遇到的问题与解决方案

| 问题 | 原因 | 解决方案 |
|------|------|----------|
| 会话元数据无处存 | 前端随机生成 conversation_id，后端无登记 | 新增 `ConversationModel` 表，chat 时自动落库 |
| 删除会话需同步清理 | thread 状态与 DB 记录分离 | 删除时同时调 langgraph `delete_history(thread_id)` |

### 验证方法
```
POST   /api/conversations           新建
GET    /api/conversations           列表
PATCH  /api/conversations/{id}      重命名
DELETE /api/conversations/{id}      删除
GET    /api/conversations/{id}/messages  历史
```

### 验收标准
- 新建会话立即出现在列表。
- 切换会话加载对应历史消息。
- 删除后列表移除、thread 状态清理。

---

## 阶段 7 — 生产化打磨

### 目标
日志落盘、配置模板、一键启停脚本。

### 实现内容

| 文件 | 改动 |
|------|------|
| `.env.example` | 从 4 行补全为 63 行完整配置模板（8 大类） |
| 各服务 `utils/logger.py` | 增加 `RotatingFileHandler` 落盘 `logs/app.log`（5MB×3 轮转） |
| `start_all.ps1` | 一键启动 5 服务（按序开窗口）+ `.env`/密钥占位校验 |
| `stop_all.ps1` | 按端口停止 5 服务 |
| `.gitignore` | 补充 `*/logs/`、`*.db` |

### 验证方法
1. 重启各服务，检查 `logs/app.log` 生成。
2. 5 服务健康检查 + 一次端到端对话。

### 验收标准
- 4 个服务均生成日志文件。
- 服务重启后功能正常。
- 启动脚本可顺序拉起全部服务。

---

## 最终改造 — PostgreSQL + Redis 持久化

### 目标
按实际配置启用 PostgreSQL（持久化）与 Redis（文档注册表），替换此前的内存/SQLite 方案。

### 实现要点

**langgraph_service → Postgres**
- 新增 `my_agent/runtime.py`：`PostgresSaver`（多轮持久化）+ `PostgresStore`（长期记忆持久化），启动时 `setup()` 建表。
- `agent.py` 的 `MemorySaver()` → `checkpointer`；`memory.py` 的 `InMemoryStore` → Postgres `store`。

**main_service → Postgres**
- `db.py` 检测到真实 Postgres URL 时自动使用（占位密码才回退 SQLite）。

**rag_api_service → Redis**
- 新增 `core/redis_store.py`：文档注册表（hash `rag:documents`）。
- 上传注册、列表从 Redis 读（空则扫目录回填）、删除移除、reset 清空。

### 遇到的问题与解决方案

| 问题 | 原因 | 解决方案 |
|------|------|----------|
| langgraph `AsyncPostgresSaver` 导入失败 | venv 缺 psycopg 二进制（libpq） | pyproject 加 `psycopg[binary]`、`psycopg-pool`，`uv sync` |
| 同步/异步 checkpointer 选择 | 图为同步 `invoke` | 用同步版 `PostgresSaver`/`PostgresStore` |
| `REDIS_HOST` 行首有空格 | 手写 `.env` 缩进 | `python-dotenv` 自动 strip，读取正常（已验证） |

### 验证方法
```python
# Postgres 表检查
select tablename from pg_tables where schemaname='public';
# 期望: checkpoints, checkpoint_blobs, checkpoint_writes, checkpoint_migrations,
#       store, store_migrations, users, conversations
# Redis 注册表
hlen rag:documents
```

**跨重启记忆验证**：
1. 会话发"请记住我叫张三，喜欢绿色" → 写入 Postgres store。
2. **重启 langgraph**。
3. 新会话问"我叫什么名字？喜欢什么颜色？" → 回答"张三/绿色"。

### 验收标准
- Postgres 表齐全，`checkpoints`/`conversations`/`users`/`store` 有数据。
- Redis `rag:documents` 有文档记录。
- 长期记忆**重启后仍可召回**（实测通过）。
- 5 服务全部健康，端到端对话正常。

---

## 附录 — 常用命令

```powershell
# 一键启动 / 停止
.\start_all.ps1
.\stop_all.ps1

# 单独启动（各服务目录）
uv run python run.py

# 前端
cd chat-ai-ui-main; npm run dev; npm run build

# 依赖同步
uv sync --python 3.11
```

### 验证注意
- PowerShell 中 `curl` 是 `Invoke-WebRequest` 别名，测试 API 请用 **`curl.exe`**。
- Windows 控制台中文易乱码，判定中文内容（如"参考资料"）建议用 **Python 脚本**而非 PowerShell 字符串匹配。
- 首次请求 rag 会触发本地 embedding 初始化，较慢（可达数十秒），后续请求正常。
