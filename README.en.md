# RAGent-Platform

## Introduction

An intelligent Q&A platform built on RAG (Retrieval-Augmented Generation) + GraphRAG + Agent technologies, designed for **Chinese financial prospectus documents**. The platform integrates advanced large language models, vector retrieval, and knowledge graph technology to provide intelligent question answering based on user-provided knowledge bases, suitable for enterprise knowledge management, intelligent customer service, and other scenarios.

> Detailed design docs: [`docs/详细设计/`](docs/详细设计/) (Chinese); AI development guides: [`CLAUDE.md`](CLAUDE.md) and [`CODEBUDDY.md`](CODEBUDDY.md).

## Main Features

- **Knowledge Base Management**: Supports uploading multiple document formats (txt, pdf, docx, pptx, etc.), with automatic text parsing and vectorization processing
- **MinerU Intelligent PDF Parsing**: Dual-engine PDF parsing (MinerU OCR / PyMuPDF), preserving tables, formulas, and chapter structure with paragraph source markers (`<!-- ¶N -->`)
- **Hierarchy-Aware Chunking**: Intelligently splits structured documents (e.g., prospectuses) by title hierarchy (Chapter → Section → Subsection → Item), preserving semantic integrity instead of brute-force character splitting
- **Chapter Metadata Filtering**: Automatically extracts chapter keywords from user queries (e.g., "risk factors", "business and technology") to prioritize retrieval within relevant chapters, significantly improving retrieval precision
- **Hybrid Retrieval**: Supports vector similarity + BM25 keyword hybrid search with adaptive retrieval strategy
- **GraphRAG Enhancement**: Integrated LangGraph state machine supporting multi-hop reasoning, financial database queries, and knowledge graph traversal
- **Neo4j Knowledge Graph**: Entity extraction, relationship construction, subgraph queries, and visual knowledge exploration
- **Intelligent Q&A**: Based on RAG technology, combining large language models and vector retrieval to provide accurate answers with SSE streaming output
- **Agent Enhancement**: Multi-turn dialogue and complex task processing through Agent technology
- **Conversation History Management**: Records and manages user conversation history, supporting search and review
- **Multi-user System**: Supports user registration, login, and permission management
- **Multi-model Support**: Connects to multiple large language models (DeepSeek, Ollama, Qwen, Kimi, GLM, etc.)
- **Multi-vector Database**: Supports Chroma and Milvus with one-click switching
- **Langfuse Tracing**: Integrated LLM observability platform for call chain and performance tracking

## Technology Stack

- **Backend**: Python, FastAPI, MySQL (asyncmy), ChromaDB / Milvus, Neo4j
- **Frontend**: Vue 3, Vite, pnpm, JavaScript
- **Containerization**: Docker, Docker Compose
- **AI Technologies**: RAG, GraphRAG (LangGraph), Agent, LLM, Vector Embedding
- **Observability**: Langfuse (LLM call tracing)

## Project Structure

```
RAGent-Platform/
│
├── llm_backend/              # Python FastAPI backend (port 8060)
│   ├── app/                  # Application core code
│   │   ├── agent/            # Agent module
│   │   ├── api/              # API routes (chat, auth, knowledge, graph, etc.)
│   │   ├── core/             # Core config, database, security, SSE
│   │   ├── graph_rag/        # GraphRAG state machine (LangGraph nodes + builder)
│   │   ├── models/           # SQLAlchemy ORM models
│   │   ├── rag/              # RAG core (hierarchy chunking, hybrid search, HyDE, Neo4j client, MinerU parser)
│   │   ├── schemas/          # Pydantic request/response models
│   │   └── services/         # Business services (chat, indexing, llm_factory, neo4j, etc.)
│   ├── scripts/              # Auxiliary scripts
│   ├── utils/                # Utility functions
│   ├── main.py               # FastAPI application entry
│   ├── run.py                # Dev server startup (uvicorn, port 8060)
│   ├── init_db.py            # MySQL database table initialization
│   ├── .env.example          # Environment variable template
│   ├── requirements.txt      # Python dependencies
│   └── CLAUDE.md             # AI development guide (backend)
│
├── llm_frontend/             # Vue 3 + Vite frontend (port 5173)
│   ├── src/
│   │   ├── api/              # API wrappers (graph.js, knowledge.js, etc.)
│   │   ├── assets/           # Static resources
│   │   ├── components/       # Vue components (page components + partials/)
│   │   ├── composables/      # Composables (useTheme, useToast)
│   │   ├── router/           # Vue Router configuration
│   │   └── utils/            # Utilities (sse.js, auth.js)
│   ├── index.html
│   ├── package.json          # Frontend dependencies (pnpm managed)
│   ├── vite.config.js        # Vite build config (proxies /api → localhost:8060)
│   └── CLAUDE.md             # AI development guide (frontend)
│
├── docker/                   # Docker Compose configurations
│   ├── chromadb/             # ChromaDB (port 8002)
│   └── milvus/               # Milvus (port 19530)
├── dataset/                  # Datasets (PDF originals + Markdown parsed)
├── docs/                     # Project documentation
│   └── 详细设计/             # Detailed design docs (frontend + backend)
├── test/                     # Test scripts
├── CLAUDE.md                 # AI development guide (project overview)
├── CODEBUDDY.md              # CodeBuddy project guide
├── pdf_to_md.py              # Batch PDF-to-Markdown converter
├── README.md                 # Chinese documentation
└── README.en.md              # English documentation
```

The backend is built with Python + FastAPI, using MySQL (asyncmy async driver) as the database and integrating Chroma or Milvus vector databases for knowledge storage and retrieval, with optional Neo4j for knowledge graph construction. The frontend is built with Vue 3 + Vite for a modern user interface. The overall architecture follows RAG + GraphRAG + Agent principles, supporting document upload, MinerU PDF parsing, hierarchy-aware chunking, chapter metadata filtering retrieval, and streaming intelligent Q&A.

## System Requirements

- **Python**: 3.8 or higher
- **Node.js**: 18.0 or higher
- **pnpm**: 8.0 or higher (frontend package manager)
- **Docker**: 20.10 or higher (required for vector databases)
- **Docker Compose**: 2.0 or higher
- **MySQL**: 5.7 or higher (backend database)
- **Memory**: At least 8GB available RAM
- **Disk Space**: At least 20GB available

## Installation

1.  Clone the repository:
    ```bash
    git clone <repository-url>
    cd RAGent-Platform
    ```

2.  Configure environment variables:
    ```bash
    cp llm_backend/.env.example llm_backend/.env
    # Edit llm_backend/.env to configure database, LLM service, and other parameters
    ```

    **Key configuration items:**

    - **Select vector database type** (required):
      ```bash
      # Choose chroma or milvus
      VECTOR_STORE_TYPE=chroma  # or milvus
      ```

    - **Configure vector database connection**:
      ```bash
      # Chroma config (when using chroma)
      CHROMA_HOST=localhost
      CHROMA_PORT=8002
      CHROMA_COLLECTION_NAME=your_collection_name

      # Milvus config (when using milvus)
      MILVUS_HOST=localhost
      MILVUS_PORT=19530
      MILVUS_COLLECTION_NAME=your_collection_name
      ```

    - **Configure MySQL database** (required):
      ```bash
      DB_HOST=localhost
      DB_PORT=3306
      DB_USER=root
      DB_PASSWORD=your_password
      DB_NAME=ragent_platform
      ```

    - **Select LLM service** (required):
      ```bash
      # Options: deepseek, ollama, qwen, kimi, glm
      CHAT_SERVICE=deepseek
      ```

    - **Configure corresponding model API Key** (based on selected CHAT_SERVICE):
      ```bash
      # If using deepseek
      DEEPSEEK_API_KEY=your_deepseek_api_key_here

      # If using qwen
      DASHSCOPE_API_KEY=your_dashscope_api_key

      # If using kimi
      MOONSHOT_API_KEY=your_moonshot_api_key_here

      # If using glm
      ZHIPU_API_KEY=your_zhipu_api_key_here

      # If using ollama, install and start ollama service first
      OLLAMA_BASE_URL=http://localhost:11434
      OLLAMA_CHAT_MODEL=your_chat_model_name
      ```

    - **Configure embedding model** (required):
      ```bash
      EMBEDDING_TYPE=ollama  # ollama, huggingface, openai, or custom
      EMBEDDING_MODEL=bge-m3
      EMBEDDING_DIM=1024  # Set the correct dimension for your model
      ```

    > See `llm_backend/.env.example` for complete configuration reference

3.  Create Python virtual environment and install backend dependencies:
    ```bash
    # Windows
    python -m venv llm_backend\venv
    .\llm_backend\venv\Scripts\activate

    # Linux/Mac
    python -m venv llm_backend/venv
    source llm_backend/venv/bin/activate

    # Install dependencies
    pip install -r llm_backend/requirements.txt
    ```

4.  Initialize the database:
    ```bash
    python llm_backend/init_db.py
    ```

5.  Start vector database (optional, using Docker):

    **Choose Chroma vector database:**
    ```bash
    cd docker/chromadb
    docker-compose up -d
    ```

    **Or choose Milvus vector database:**
    ```bash
    cd docker/milvus
    docker-compose up -d
    # Or start with a project name (recommended)
    docker-compose -p ragent-platform up -d
    ```

    > Note: Only one vector database is needed. Milvus is suitable for large-scale data scenarios, while Chroma is more lightweight.

6.  Start the backend service (run from project root):
    ```bash
    # Activate virtual environment first (if not already activated)
    # Windows:
    .\llm_backend\venv\Scripts\activate
    # Linux/Mac:
    source llm_backend/venv/bin/activate

    python llm_backend/run.py
    ```

7.  Install frontend dependencies:
    ```bash
    cd llm_frontend
    pnpm install
    ```

8.  Start the frontend service:
    ```bash
    pnpm dev
    ```

## Accessing Services

Once started successfully, access the services at:

- **Frontend UI**: http://localhost:5173
- **Backend API**: http://localhost:8060
- **API Documentation**: http://localhost:8060/docs
- **ChromaDB**: http://localhost:8002 (if using Chroma)
- **Milvus**: http://localhost:19530 (if using Milvus)

## Stopping Services

**Stop frontend and backend services:**
```bash
# Stop backend (Ctrl+C or close terminal)
# Stop frontend (Ctrl+C or close terminal)
```

**Stop vector database services:**
```bash
# If using Chroma
cd docker/chromadb
docker-compose down

# If using Milvus
cd docker/milvus
docker-compose down
```

## Usage

1.  **User Authentication**: Access the frontend interface, register a new account or login with an existing account
2.  **Knowledge Management**: Upload documents in the "Knowledge Management" page; the system automatically processes vectorization
3.  **Intelligent Chat**: Chat with the system in the "AI Chat" page; the system provides accurate answers based on the knowledge base
4.  **Chat History**: View and manage conversation history records, supporting search by time or keywords
5.  **System Management**: Administrators can perform user management, system configuration, and other operations

## Data Persistence

Vector database data is stored persistently:

- **ChromaDB**: Data stored in `docker/chromadb/data` directory
- **Milvus**: Data stored in `docker/milvus/volumes` directory

Data is retained even after stopping and restarting Docker containers. To completely clear data:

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

## Troubleshooting

**1. Vector database connection failure**
- Check that Docker service is running normally
- Verify vector database containers are started: `docker ps`
- Check port availability: `netstat -an | grep 8002` (Chroma) or `netstat -an | grep 19530` (Milvus)
- Verify `VECTOR_STORE_TYPE` in `.env` is configured correctly

**2. LLM invocation failure**
- Check that `CHAT_SERVICE` is correctly configured in `.env`
- Verify the corresponding API Key is correctly filled in
- If using Ollama, ensure Ollama service is started: `ollama serve`
- Check network connectivity

**3. Embedding vector failure**
- Check `EMBEDDING_TYPE` and `EMBEDDING_MODEL` configuration
- Verify the embedding model is correctly installed (e.g., for Ollama: `ollama pull bge-m3`)
- Check that `EMBEDDING_DIM` matches the actual model dimension

**4. Frontend cannot access backend**
- Check that the backend service is running normally
- Verify port 8060 is not occupied
- Check browser console for CORS errors
- Verify Vite proxy configuration is correct (`/api` → `http://localhost:8060` in `vite.config.js`)

**5. Docker container startup failure**
- Check if Docker has sufficient resources (memory, disk space)
- View container logs: `docker-compose logs -f`
- Try rebuilding the image: `docker-compose build --no-cache`

**6. MySQL database connection failure**
- Verify MySQL service is running
- Check `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME` in `.env`
- Ensure the database exists: `CREATE DATABASE IF NOT EXISTS ragent_platform`
- Run `python llm_backend/init_db.py` to initialize tables

**7. Ollama model not found**
- First install Ollama: visit https://ollama.com/download
- Download the appropriate version for your OS
- Start Ollama service: `ollama serve`
- Pull required models:
  ```bash
  ollama pull qwen2.5:7b  # Chat model
  ollama pull bge-m3       # Embedding model
  ```
- Configure correct model names in `.env`

## Contributing

1.  Fork the repository
2.  Create your feature branch (`git checkout -b feature/AmazingFeature`)
3.  Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4.  Push to the branch (`git push origin feature/AmazingFeature`)
5.  Open a Pull Request

## Key Features

1.  Based on RAG + GraphRAG + Agent technology, providing more accurate Q&A capabilities
2.  Supports uploading and processing of multiple document formats (txt, pdf, docx, pptx, etc.)
3.  **MinerU Dual-Engine PDF Parsing**: OCR + native parsing, preserving tables, formulas, and chapter structure
4.  **Hierarchy-Aware Chunking**: Intelligently splits structured documents by title hierarchy, with chunks carrying chapter metadata for higher retrieval precision
5.  **Chapter Metadata Filtering**: Automatically identifies chapter keywords in queries, prioritizes retrieval within relevant chapters
6.  **Hybrid Retrieval**: Vector + BM25 keyword joint retrieval with adaptive strategy selection
7.  **Neo4j Knowledge Graph**: Entity extraction, relationship construction, and visualization
8.  Provides an intuitive and easy-to-use Web management interface
9.  Supports multi-user system and permission management
10. Modular design, easy to extend and customize
11. Supports integration with multiple large language models (DeepSeek, Ollama, Qwen, Kimi, GLM, etc.)
12. Provides Langfuse call chain tracing and monitoring

## Reference Links

- [`CLAUDE.md`](CLAUDE.md) — AI development guide (project overview)
- [`CODEBUDDY.md`](CODEBUDDY.md) — CodeBuddy project guide
- [`docs/详细设计/`](docs/详细设计/) — Detailed design documentation
- [Backend CLAUDE.md](llm_backend/CLAUDE.md) — Backend development guide
- [Frontend CLAUDE.md](llm_frontend/CLAUDE.md) — Frontend development guide
