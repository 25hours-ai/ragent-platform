# RAGent-Platform

#### Description
An intelligent conversational platform built on RAG (Retrieval-Augmented Generation) + Agent technologies, supporting knowledge base management, intelligent Q&A, and conversation history management. This platform integrates advanced large language models and vector retrieval technology to perform intelligent question answering based on user-provided knowledge bases, suitable for enterprise knowledge management, intelligent customer service, and other scenarios.

## Main Features

- **Knowledge Base Management**: Supports uploading multiple document formats (txt, pdf, docx, etc.), with automatic text parsing and vectorization processing
- **Hierarchy-Aware Chunking**: Intelligently splits structured documents (e.g., prospectuses) by title hierarchy (Chapter → Section → Subsection → Item), preserving semantic integrity instead of brute-force character splitting
- **Chapter Metadata Filtering**: Automatically extracts chapter keywords from user queries (e.g., "risk factors", "business and technology") to prioritize retrieval within relevant chapters, significantly improving retrieval precision
- **Intelligent Q&A**: Based on RAG technology, combining large language models and vector retrieval to provide accurate knowledge-based answers
- **Agent Enhancement**: Multi-turn dialogue and complex task processing through Agent technology
- **Conversation History Management**: Records and manages user conversation history, supporting search and review
- **Multi-user System**: Supports user registration, login, and permission management
- **Multi-model Support**: Can connect to multiple large language models (such as DeepSeek, Ollama, Qwen, Kimi, GLM-4.5, etc.)
- **Multi-vector Database**: Supports Chroma and Milvus vector databases

## Technology Stack

- **Backend**: Python, FastAPI, SQLite, ChromaDB/Milvus
- **Frontend**: Vue3, Vite, JavaScript
- **Containerization**: Docker, Docker Compose
- **AI Technologies**: RAG, LLM, Vector Embedding

## Project Structure

```
RAGent-Platform/
│
├── docker/                   # Docker configurations
│   ├── chromadb/             # Chroma vector database Docker configuration
│   │   ├── ENCODING_FIX.md
│   │   ├── README.md
│   │   ├── docker-compose.yml
│   │   └── fix_encoding_issue.py
│   └── milvus/               # Milvus vector database Docker configuration
│       ├── README.md
│       └── docker-compose.yml
│
├── llm_backend/              # Python backend core
│   ├── app/                  # Application core code
│   │   ├── agent/            # Agent module
│   │   ├── api/              # API interface definitions
│   │   ├── core/             # Core configurations and functions
│   │   ├── graph_rag/        # Graph structure RAG implementation
│   │   ├── models/           # Data models
│   │   ├── rag/              # RAG core functionality (hierarchy-aware chunking, chapter metadata filtering, hybrid retrieval)
│   │   ├── schemas/          # Request and response models
│   │   └── services/         # Service layer
│   ├── scripts/              # Startup and auxiliary scripts
│   ├── utils/                # Utility functions
│   ├── main.py               # FastAPI main entry
│   ├── run.py                # Application startup script
│   ├── init_db.py            # Database initialization
│   └── requirements.txt      # Backend dependencies
│
├── llm_frontend/             # Vue3 frontend project
│   ├── src/                  # Frontend source code
│   │   ├── components/       # Vue components
│   │   ├── router/           # Routing configuration
│   │   └── assets/           # Static resources
│   ├── index.html
│   ├── package.json          # Frontend dependency configuration
│   └── vite.config.js        # Vite build configuration
│
├── .gitignore
├── LICENSE
├── README.md                 # Chinese documentation
└── README.en.md              # English documentation
```

The backend is built with Python + FastAPI, using SQLite as the database and integrating Chroma or Milvus vector databases for knowledge storage and retrieval. The frontend is built with Vue3 + Vite for a modern user interface. The overall architecture follows RAG principles, supporting document upload, knowledge base construction, hierarchy-aware chunking, chapter metadata filtering retrieval, and intelligent Q&A.

#### Installation

1.  Clone the repository:
    ```bash
    git clone <repository-url>
    cd ragent-platform-gitee
    ```

2.  Configure environment variables:
    ```bash
    cd llm_backend
    cp .env.example .env
    # Edit the .env file to configure database, LLM service and other parameters
    ```

3.  Install backend dependencies:
    ```bash
    pip install -r requirements.txt
    ```

4.  Initialize the database:
    ```bash
    python init_db.py
    ```

5.  Start Chroma vector database (optional, using Docker):
    ```bash
    cd docker/chromadb
    docker-compose up -d
    ```

6.  Start the backend service:
    ```bash
    cd llm_backend
    python run.py
    # Or use the script to start:
    # Windows: scripts\start_api.bat
    # Linux/Mac: scripts/start_api.sh
    ```

7.  Install frontend dependencies:
    ```bash
    cd llm_frontend
    npm install
    ```

8.  Start the frontend service:
    ```bash
    npm run dev
    ```

#### Instructions

1.  **User Authentication**: Access the frontend interface, register a new account or login with an existing account
2.  **Knowledge Management**: Upload documents in the "Knowledge Management" page, supporting multiple formats (such as txt, pdf, docx, etc.), the system will automatically process vectorization
3.  **Intelligent Chat**: Chat with the system in the "AI Chat" page, the system will provide accurate answers based on the knowledge base content
4.  **Chat History**: View and manage chat history records, supporting search by time or keywords
5.  **System Management**: Administrators can perform user management, system configuration and other operations

#### Contribution

1.  Fork the repository
2.  Create your feature branch (`git checkout -b feature/AmazingFeature`)
3.  Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4.  Push to the branch (`git push origin feature/AmazingFeature`)
5.  Open a Pull Request

#### Key Features

1.  Based on RAG + Agent technology, providing more accurate Q&A capabilities
2.  Supports uploading and processing of multiple document formats (txt, pdf, docx, etc.)
3.  **Hierarchy-Aware Chunking**: Intelligently splits structured documents by title hierarchy, with chunks carrying chapter/section metadata for higher retrieval precision
4.  **Chapter Metadata Filtering**: Automatically identifies chapter keywords in queries, prioritizes retrieval within relevant chapters, then supplements with unfiltered results
5.  Provides an intuitive and easy-to-use Web management interface
6.  Supports multi-user system and permission management
7.  Modular design, easy to extend and customize
8.  Supports integration with multiple large language models (DeepSeek, Ollama, Qwen, Kimi, GLM-4.5, etc.)