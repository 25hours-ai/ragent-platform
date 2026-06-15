# RAGent-Platform

## 介绍

一个基于 RAG (Retrieval-Augmented Generation) + GraphRAG + Agent 技术构建的**中文金融招股书智能问答平台**。平台整合了先进的大语言模型、向量检索和知识图谱技术，能够基于用户提供的知识库进行智能问答，适用于企业知识管理、智能客服等场景。

> 详细设计文档见 [`docs/详细设计/`](docs/详细设计/)；AI 协同开发指南见 [`CLAUDE.md`](CLAUDE.md) 和 [`CODEBUDDY.md`](CODEBUDDY.md)。

## 主要功能

- **知识库管理**：支持多种文档格式上传（txt、pdf、docx、pptx 等），自动进行文本解析和向量化处理
- **MinerU PDF 智能解析**：双引擎 PDF 解析（MinerU OCR / PyMuPDF），保留表格、公式和章节结构，注入段落标记（`<!-- ¶N -->`）实现溯源
- **层级感知切分**：针对招股说明书等结构化文档，按「章→节→款→条」标题层级智能拆分，避免暴力字符切分破坏语义完整性
- **章节元数据过滤检索**：自动从用户查询中提取章节关键词（如"风险因素""业务和技术"），优先在对应章节中检索，显著提升检索精度
- **混合检索**：支持向量相似度 + BM25 关键词混合检索，以及自适应检索策略
- **GraphRAG 增强**：集成 LangGraph 图状态机，支持多跳推理、金融数据库查询和知识图谱遍历
- **Neo4j 知识图谱**：实体抽取、关系构建、子图查询，可视化展示知识关联
- **智能问答**：基于 RAG 技术，结合大语言模型和向量检索，提供精准的知识问答，支持 SSE 流式输出
- **Agent 增强**：通过 Agent 技术实现多轮对话和复杂任务处理
- **对话历史管理**：记录和管理用户对话历史，支持搜索和回顾
- **多用户系统**：支持用户注册、登录和权限管理
- **多模型支持**：可对接多种大语言模型（DeepSeek、Ollama、Qwen、Kimi、GLM 等）
- **多向量数据库**：支持 Chroma 和 Milvus 向量数据库，一键切换
- **Langfuse 追踪**：集成 LLM 可观测性平台，追踪调用链路与性能指标

## 技术栈

- **后端**：Python, FastAPI, MySQL (asyncmy), ChromaDB / Milvus, Neo4j
- **前端**：Vue 3, Vite, pnpm, JavaScript
- **容器化**：Docker, Docker Compose
- **AI 技术**：RAG, GraphRAG (LangGraph), Agent, LLM, Vector Embedding
- **可观测性**：Langfuse（LLM 调用追踪）

## 项目结构

```
RAGent-Platform/
│
├── llm_backend/              # Python FastAPI 后端（端口 8060）
│   ├── app/                  # 应用核心代码
│   │   ├── agent/            # Agent 模块
│   │   ├── api/              # API 接口定义（chat, auth, knowledge, graph 等）
│   │   ├── core/             # 核心配置、数据库、安全、SSE
│   │   ├── graph_rag/        # GraphRAG 图状态机（LangGraph nodes + builder）
│   │   ├── models/           # SQLAlchemy ORM 数据模型
│   │   ├── rag/              # RAG 核心（层级切分、混合检索、HyDE、Neo4j 客户端、MinerU 解析）
│   │   ├── schemas/          # Pydantic 请求/响应模型
│   │   └── services/         # 业务服务层（chat, indexing, llm_factory, neo4j 等）
│   ├── scripts/              # 辅助脚本
│   ├── utils/                # 工具函数
│   ├── main.py               # FastAPI 应用入口
│   ├── run.py                # 开发服务器启动（uvicorn，端口 8060）
│   ├── init_db.py            # MySQL 数据库表初始化
│   ├── .env.example          # 环境变量模板
│   ├── requirements.txt      # Python 依赖
│   └── CLAUDE.md             # AI 协同开发指南（后端）
│
├── llm_frontend/             # Vue 3 + Vite 前端（端口 5173）
│   ├── src/
│   │   ├── api/              # API 封装（graph.js, knowledge.js 等）
│   │   ├── assets/           # 静态资源
│   │   ├── components/       # Vue 组件（页面组件 + partials/ 子组件）
│   │   ├── composables/      # 组合式函数（useTheme, useToast）
│   │   ├── router/           # Vue Router 路由配置
│   │   └── utils/            # 工具函数（sse.js, auth.js）
│   ├── index.html
│   ├── package.json          # 前端依赖（pnpm 管理）
│   ├── vite.config.js        # Vite 构建配置（代理 /api → localhost:8060）
│   └── CLAUDE.md             # AI 协同开发指南（前端）
│
├── docker/                   # Docker Compose 配置
│   ├── chromadb/             # ChromaDB（端口 8002）
│   └── milvus/               # Milvus（端口 19530）
├── dataset/                  # 数据集（PDF 原文 + Markdown 解析结果）
├── docs/                     # 项目文档
│   └── 详细设计/             # 前后端详细设计文档
├── test/                     # 测试脚本
├── CLAUDE.md                 # AI 协同开发指南（项目总览）
├── CODEBUDDY.md              # CodeBuddy 项目指南
├── pdf_to_md.py              # PDF 批量转 Markdown 工具
├── README.md                 # 中文说明文档
└── README.en.md              # 英文说明文档
```

后端采用 Python + FastAPI 构建，使用 MySQL (asyncmy 异步驱动) 作为数据库，集成 Chroma 或 Milvus 向量数据库用于知识存储和检索，可选用 Neo4j 构建知识图谱。前端使用 Vue 3 + Vite 构建现代化用户界面。整体采用 RAG + GraphRAG + Agent 架构，支持文档上传、MinerU PDF 解析、层级感知切分、章节元数据过滤检索和流式智能问答。

## 系统要求

- **Python**: 3.8 或更高版本
- **Node.js**: 18.0 或更高版本
- **pnpm**: 8.0 或更高版本（前端包管理器）
- **Docker**: 20.10 或更高版本（向量数据库必需）
- **Docker Compose**: 2.0 或更高版本
- **MySQL**: 5.7 或更高版本（后端数据库）
- **内存**: 至少 8GB 可用内存
- **磁盘空间**: 至少 20GB 可用空间

#### 安装教程

1.  克隆项目代码：
    ```bash
    git clone <repository-url>
    cd RAGent-Platform
    ```

2.  配置环境变量：
    ```bash
    cp llm_backend/.env.example llm_backend/.env
    # 编辑 llm_backend/.env 配置数据库、LLM 服务等参数
    ```

    **重要配置项说明：**

    - **选择向量数据库类型**（必须配置）：
      ```bash
      # 选择 chroma 或 milvus
      VECTOR_STORE_TYPE=chroma  # 或 milvus
      ```

    - **配置向量数据库连接**：
      ```bash
      # Chroma 配置（使用 chroma 时）
      CHROMA_HOST=localhost
      CHROMA_PORT=8002
      CHROMA_COLLECTION_NAME=your_collection_name

      # Milvus 配置（使用 milvus 时）
      MILVUS_HOST=localhost
      MILVUS_PORT=19530
      MILVUS_COLLECTION_NAME=your_collection_name
      ```

    - **配置 MySQL 数据库**（必须配置）：
      ```bash
      DB_HOST=localhost
      DB_PORT=3306
      DB_USER=root
      DB_PASSWORD=your_password
      DB_NAME=ragent_platform
      ```

    - **选择 LLM 模型服务**（必须配置）：
      ```bash
      # 可选: deepseek, ollama, qwen, kimi, glm
      CHAT_SERVICE=deepseek
      ```

    - **配置对应的模型 API Key**（根据选择的 CHAT_SERVICE 配置）：
      ```bash
      # 如果使用 deepseek
      DEEPSEEK_API_KEY=your_deepseek_api_key_here

      # 如果使用 qwen
      DASHSCOPE_API_KEY=your_dashscope_api_key

      # 如果使用 kimi
      MOONSHOT_API_KEY=your_moonshot_api_key_here

      # 如果使用 glm
      ZHIPU_API_KEY=your_zhipu_api_key_here

      # 如果使用 ollama，需要先安装并启动 ollama 服务
      OLLAMA_BASE_URL=http://localhost:11434
      OLLAMA_CHAT_MODEL=your_chat_model_name
      ```

    - **配置嵌入模型**（必须配置）：
      ```bash
      EMBEDDING_TYPE=ollama  # ollama, huggingface, openai 或 custom
      EMBEDDING_MODEL=bge-m3
      EMBEDDING_DIM=1024  # 根据模型设置正确的维度
      ```

    > 完整配置说明请参考 `llm_backend/.env.example` 文件

3.  创建 Python 虚拟环境并安装后端依赖：
    ```bash
    # Windows
    python -m venv llm_backend\venv
    .\llm_backend\venv\Scripts\activate

    # Linux/Mac
    python -m venv llm_backend/venv
    source llm_backend/venv/bin/activate

    # 安装依赖
    pip install -r llm_backend/requirements.txt
    ```

4.  初始化数据库：
    ```bash
    python llm_backend/init_db.py
    ```

5.  启动向量数据库（可选，使用 Docker）：

    **选择 Chroma 向量数据库：**
    ```bash
    cd docker/chromadb
    docker-compose up -d
    ```

    **或选择 Milvus 向量数据库：**
    ```bash
    cd docker/milvus
    docker-compose up -d
    # 或使用项目名称启动（推荐）
    docker-compose -p ragent-platform up -d
    ```

    > 注意：只需选择一种向量数据库，不需要同时启动两个。Milvus 适合大规模数据场景，Chroma 更轻量级。

6.  启动后端服务（在项目根目录下执行）：
    ```bash
    # 先激活虚拟环境（如果尚未激活）
    # Windows:
    .\llm_backend\venv\Scripts\activate
    # Linux/Mac:
    source llm_backend/venv/bin/activate

    python llm_backend/run.py
    ```

7.  安装前端依赖：
    ```bash
    cd llm_frontend
    pnpm install
    ```

8.  启动前端服务：
    ```bash
    pnpm dev
    ```

## 访问服务

启动成功后，可以通过以下地址访问各服务：

- **前端界面**: http://localhost:5173
- **后端 API**: http://localhost:8060
- **API 文档**: http://localhost:8060/docs
- **ChromaDB**: http://localhost:8002（如果使用 Chroma）
- **Milvus**: http://localhost:19530（如果使用 Milvus）

## 停止服务

**停止前后端服务：**

```bash
# 停止后端服务（按 Ctrl+C 或关闭终端）
# 停止前端服务（按 Ctrl+C 或关闭终端）
```

**停止向量数据库服务：**

```bash
# 如果使用 Chroma
cd docker/chromadb
docker-compose down

# 如果使用 Milvus
cd docker/milvus
docker-compose down
```

## 使用说明

1.  **用户认证**：访问前端界面，注册新账户或使用已有账户登录系统
2.  **知识库管理**：在"知识管理"页面上传文档，支持多种格式（如txt、pdf、docx等），系统会自动进行向量化处理
3.  **智能对话**：在"AI对话"页面与系统进行对话，系统会基于知识库内容提供精准回答
4.  **对话历史**：查看和管理历史对话记录，支持按时间或关键词搜索
5.  **系统管理**：管理员可进行用户管理、系统配置等操作

## 数据持久化

向量数据库的数据会持久化存储：

- **ChromaDB**: 数据存储在 `docker/chromadb/data` 目录
- **Milvus**: 数据存储在 `docker/milvus/volumes` 目录

即使停止和重启 Docker 容器，数据也会保留。如果需要完全清除数据：

```bash
# Chroma
cd docker/chromadb
docker-compose down -v
rm -rf ./data

# Milvus
cd docker/milvus
docker-compose down -v
rm -rf ./volumes
```

## 故障排除

**1. 向量数据库连接失败**

- 检查 Docker 服务是否正常运行
- 确认向量数据库容器已启动：`docker ps`
- 检查端口是否被占用：`netstat -an | grep 8002`（Chroma）或 `netstat -an | grep 19530`（Milvus）
- 确认 `.env` 文件中的 `VECTOR_STORE_TYPE` 配置正确

**2. LLM 调用失败**

- 检查 `.env` 文件中 `CHAT_SERVICE` 是否正确配置
- 确认对应的 API Key 已正确填写
- 如果使用 Ollama，确保 Ollama 服务已启动：`ollama serve`
- 检查网络连接是否正常

**3. 嵌入向量失败**

- 检查 `EMBEDDING_TYPE` 和 `EMBEDDING_MODEL` 配置是否正确
- 确认嵌入向量模型已正确安装（如使用 Ollama：`ollama pull bge-m3`）
- 检查 `EMBEDDING_DIM` 是否与模型实际维度匹配

**4. 前端无法访问后端**

- 检查后端服务是否正常运行
- 确认端口 8060 未被占用
- 检查浏览器控制台是否有跨域错误
- 确认 Vite 代理配置正确（`vite.config.js` 中 `/api` → `http://localhost:8060`）

**5. Docker 容器启动失败**

- 检查 Docker 是否有足够的资源（内存、磁盘空间）
- 查看容器日志：`docker-compose logs -f`
- 尝试重新构建镜像：`docker-compose build --no-cache`

**6. MySQL 数据库连接失败**

- 确认 MySQL 服务已启动
- 检查 `.env` 中的 `DB_HOST`、`DB_PORT`、`DB_USER`、`DB_PASSWORD`、`DB_NAME` 配置
- 确认数据库已创建：`CREATE DATABASE IF NOT EXISTS ragent_platform`
- 运行 `python llm_backend/init_db.py` 初始化数据表

**7. 使用 Ollama 时提示模型不存在**

- 首先安装 Ollama：访问 https://ollama.com/download
- 下载并安装适合您操作系统的版本
- 启动 Ollama 服务：`ollama serve`
- 拉取所需的模型：
  ```bash
  ollama pull qwen2.5:7b  # 对话模型
  ollama pull bge-m3  # 嵌入模型
  ```
- 在 `.env` 文件中配置正确的模型名称

## 参与贡献

1.  Fork 本仓库
2.  创建功能分支 (`git checkout -b feature/AmazingFeature`)
3.  提交更改 (`git commit -m 'Add some AmazingFeature'`)
4.  推送到分支 (`git push origin feature/AmazingFeature`)
5.  创建 Pull Request

## 特性

1.  基于 RAG + GraphRAG + Agent 技术，提供更准确的问答能力
2.  支持多种文档格式上传和处理（txt、pdf、docx、pptx 等）
3.  **MinerU 双引擎 PDF 解析**：OCR + 原生解析，保留表格、公式和章节结构
4.  **层级感知切分**：招股说明书等结构化文档按标题层级智能拆分，chunk 携带章节元数据，检索精度更高
5.  **章节元数据过滤**：自动识别查询中的章节关键词，优先在相关章节检索，先过滤后补充
6.  **混合检索**：向量 + BM25 关键词联合检索，支持自适应策略选择
7.  **Neo4j 知识图谱**：实体抽取、关系构建与可视化
8.  提供直观易用的 Web 管理界面
9.  支持多用户系统和权限管理
10. 模块化设计，易于扩展和定制
11. 支持对接多种大语言模型（DeepSeek、Ollama、Qwen、Kimi、GLM 等）
12. 提供 Langfuse 调用链路追踪和监控功能

## 参考链接

- [`CLAUDE.md`](CLAUDE.md) — AI 协同开发指南（项目总览）
- [`CODEBUDDY.md`](CODEBUDDY.md) — CodeBuddy 项目指南
- [`docs/详细设计/`](docs/详细设计/) — 前后端详细设计文档
- [后端 CLAUDE.md](llm_backend/CLAUDE.md) — 后端开发指南
- [前端 CLAUDE.md](llm_frontend/CLAUDE.md) — 前端开发指南
