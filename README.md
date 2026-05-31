# RAGent-Platform

## 介绍
一个基于RAG (Retrieval-Augmented Generation) + Agent 技术构建的智能对话平台，支持知识库管理、智能问答、对话历史管理等功能。该平台整合了先进的大语言模型和向量检索技术，能够基于用户提供的知识库进行智能问答，适用于企业知识管理、智能客服等场景。

## 软件架构
## 主要功能

- **知识库管理**：支持多种文档格式上传（txt、pdf、docx等），自动进行文本解析和向量化处理
- **层级感知切分**：针对招股说明书等结构化文档，按「章→节→款→条」标题层级智能拆分，避免暴力字符切分破坏语义完整性
- **章节元数据过滤检索**：自动从用户查询中提取章节关键词（如"风险因素""业务和技术"），优先在对应章节中检索，显著提升检索精度
- **智能问答**：基于 RAG 技术，结合大语言模型和向量检索，提供精准的知识问答
- **Agent 增强**：通过 Agent 技术实现多轮对话和复杂任务处理
- **对话历史管理**：记录和管理用户对话历史，支持搜索和回顾
- **多用户系统**：支持用户注册、登录和权限管理
- **多模型支持**：可对接多种大语言模型（如 Ollama、DeepSeek、Qwen、Kimi、GLM-4.5 等）
- **多向量数据库**：支持 Chroma 和 Milvus 等向量数据库

## 技术栈

- **后端**：Python, FastAPI, SQLite, ChromaDB/Milvus
- **前端**：Vue3, Vite, JavaScript
- **容器化**：Docker, Docker Compose
- **AI 技术**：RAG, LLM, Vector Embedding

## 项目结构

```
RAGent-Platform/
│
├── docker/                   # Docker 相关配置
│   ├── chromadb/             # Chroma 向量数据库 Docker 配置
│   │   ├── ENCODING_FIX.md
│   │   ├── README.md
│   │   ├── docker-compose.yml
│   │   └── fix_encoding_issue.py
│   └── milvus/               # Milvus 向量数据库 Docker 配置
│       ├── README.md
│       └── docker-compose.yml
│
├── llm_backend/              # Python 后端核心
│   ├── app/                  # 应用核心代码
│   │   ├── agent/            # Agent 模块
│   │   ├── api/              # API 接口定义
│   │   ├── core/             # 核心配置和功能
│   │   ├── graph_rag/        # 图结构 RAG 实现
│   │   ├── models/           # 数据模型
│   │   ├── rag/              # RAG 核心功能（层级感知切分、章节元数据过滤、混合检索）
│   │   ├── schemas/          # 请求响应模型
│   │   └── services/         # 服务层
│   ├── scripts/              # 启动和辅助脚本
│   ├── utils/                # 工具函数
│   ├── main.py               # FastAPI 主入口
│   ├── run.py                # 应用启动脚本
│   ├── init_db.py            # 数据库初始化
│   └── requirements.txt      # 后端依赖
│
├── llm_frontend/             # Vue3 前端项目
│   ├── src/                  # 前端源代码
│   │   ├── components/       # Vue 组件
│   │   ├── router/           # 路由配置
│   │   └── assets/           # 静态资源
│   ├── index.html
│   ├── package.json          # 前端依赖配置
│   └── vite.config.js        # Vite 构建配置
│
├── .gitignore
├── LICENSE
├── README.md                 # 中文说明文档
└── README.en.md              # 英文说明文档
```

后端采用 Python + FastAPI 构建，使用 SQLite 作为数据库，集成 Chroma 或 Milvus 向量数据库用于知识存储和检索。前端使用 Vue3 + Vite 构建现代化用户界面。整体采用 RAG 架构，支持文档上传、知识库构建、层级感知切分、章节元数据过滤检索和智能问答。

## 系统要求

- **Python**: 3.8 或更高版本
- **Node.js**: 16.0 或更高版本
- **Docker**: 20.10 或更高版本
- **Docker Compose**: 2.0 或更高版本
- **内存**: 至少 4GB 可用内存（建议 8GB+）
- **磁盘空间**: 至少 10GB 可用空间

#### 安装教程

1.  克隆项目代码：
    ```bash
    git clone <repository-url>
    cd ragent-platform-gitee
    ```

2.  配置环境变量：
    ```bash
    cd llm_backend
    cp .env.example .env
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

3.  安装后端依赖：
    ```bash
    pip install -r requirements.txt
    ```

4.  初始化数据库：
    ```bash
    python init_db.py
    ```

5.  启动向量数据库（可选，使用Docker）：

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

6.  启动后端服务：
    ```bash
    cd llm_backend
    python run.py
    # 或者使用脚本启动
    # Windows: scripts\start_api.bat
    # Linux/Mac: scripts/start_api.sh
    ```

7.  安装前端依赖：
    ```bash
    cd llm_frontend
    npm install
    ```

8.  启动前端服务：
```bash
npm run dev
```

## 访问服务

启动成功后，可以通过以下地址访问各服务：

- **前端界面**: http://localhost:5173
- **后端 API**: http://localhost:8000
- **API 文档**: http://localhost:8000/docs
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
- 确认端口 8000 未被占用
- 检查浏览器控制台是否有跨域错误
- 查看后端日志：`docker-compose logs -f`（如果是 Docker 部署）

**5. Docker 容器启动失败**

- 检查 Docker 是否有足够的资源（内存、磁盘空间）
- 查看容器日志：`docker-compose logs -f`
- 尝试重新构建镜像：`docker-compose build --no-cache`

**6. 使用 Ollama 时提示模型不存在**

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

1.  基于 RAG + Agent 技术，提供更准确的问答能力
2.  支持多种文档格式上传和处理（txt、pdf、docx等）
3.  **层级感知切分**：招股说明书等结构化文档按标题层级智能拆分，chunk 携带章节元数据，检索精度更高
4.  **章节元数据过滤**：自动识别查询中的章节关键词，优先在相关章节检索，先过滤后补充
5.  提供直观易用的 Web 管理界面
6.  支持多用户系统和权限管理
7.  模块化设计，易于扩展和定制
8.  支持对接多种大语言模型（DeepSeek、Ollama、Qwen、Kimi、GLM-4.5等）
9.  提供详细的日志记录和监控功能
