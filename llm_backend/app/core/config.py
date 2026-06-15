from pydantic_settings import BaseSettings
from enum import Enum
from pathlib import Path
from urllib.parse import quote_plus

# 获取项目根目录
ROOT_DIR = Path(__file__).parent.parent.parent
ENV_FILE = ROOT_DIR / ".env"

class ServiceType(str, Enum):
    DEEPSEEK = "deepseek"
    OLLAMA = "ollama"
    QWEN = "qwen"
    KIMI = "kimi"
    GLM = "glm"

class Settings(BaseSettings):
    # Server settings
    SERVICE_NAME: str
    # Logging settings
    LOG_LEVEL: str = "DEBUG"  # 日志级别：DEBUG, INFO, WARNING, ERROR, CRITICAL
    
    # Deepseek settings
    DEEPSEEK_API_KEY: str
    DEEPSEEK_BASE_URL: str
    DEEPSEEK_MODEL: str
    
    # Vision Model settings (独立配置)
    VISION_API_KEY: str
    VISION_BASE_URL: str
    VISION_MODEL: str
    
    # Ollama settings
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_CHAT_MODEL: str = ""
    OLLAMA_REASON_MODEL: str = ""
    OLLAMA_EMBEDDING_MODEL: str = "bge-m3:latest"
    OLLAMA_AGENT_MODEL: str = ""
    OLLAMA_RERANK_MODEL: str = "bge-rerank:q8"
    
    # DashScope (Qwen) settings
    DASHSCOPE_API_KEY: str = ""
    DASHSCOPE_BASE_URL: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    DASHSCOPE_MODEL: str = "qwen-plus"
    DASHSCOPE_FINANCE_MODEL: str = "Tongyi-Finance-14B-Chat"  # Qwen Finance模型名称
    
    # Moonshot (Kimi) settings
    MOONSHOT_API_KEY: str = ""
    MOONSHOT_BASE_URL: str = "https://api.moonshot.cn/v1"
    MOONSHOT_MODEL: str = "moonshot-v1-8k"
    
    # Zhipu (GLM) settings
    ZHIPU_API_KEY: str = ""
    ZHIPU_BASE_URL: str = "https://open.bigmodel.cn/api/paas/v4/"
    ZHIPU_MODEL: str = "glm-4.5"
    
    # XiaomiMimo settings (用于 LangExtract 实体抽取)
    MIMO_API_KEY: str = ""
    MIMO_BASE_URL: str = "https://token-plan-cn.xiaomimimo.com/v1"
    MIMO_MODEL: str = "mimo-v2.5-pro"
    
    # Neo4j 图谱数据库
    NEO4J_URI: str = "bolt://127.0.0.1:7687"
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str = "password"
    NEO4J_DATABASE: str = "neo4j"

    # 知识图谱开关（v2.4 新增）
    KG_ENABLED: bool = False  # 默认关闭，可通过系统设置动态开启
    
    # Service selection
    CHAT_SERVICE: ServiceType = ServiceType.OLLAMA
    REASON_SERVICE: ServiceType = ServiceType.OLLAMA
    AGENT_SERVICE: ServiceType = ServiceType.OLLAMA
    
    # Search settings
    SERPAPI_KEY: str = ""  # 设置默认值
    SEARCH_RESULT_COUNT: int = 3
    
    # Database settings
    DB_HOST: str
    DB_PORT: int
    DB_USER: str
    DB_PASSWORD: str
    DB_NAME: str
    
    # JWT settings
    SECRET_KEY: str = "your-secret-key"  # 在生产环境中使用安全的密钥
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_HOURS: int = 12
    
    # Embedding settings 
    EMBEDDING_TYPE: str = "ollama"  # ollama, huggingface, openai, custom 或 vllm
    EMBEDDING_MODEL: str = "bge-m3:latest"  # 嵌入模型名称
    EMBEDDING_API_BASE: str = "http://direct.virtaicloud.com:45608/v1/embeddings"  # 自搭建嵌入服务地址（当使用custom类型时）
    EMBEDDING_API_KEY: str = "EMPTY"  # 嵌入服务API密钥（当使用custom类型时）
    EMBEDDING_THRESHOLD: float = 0.90  # 语义相似度阈值
    EMBEDDING_DIM: int = 1024  # 嵌入向量维度
    
    # vLLM Embedding 设置（ModelScope 或其他 vLLM 部署，OpenAI 兼容）
    VLLM_BASE_URL: str = "http://localhost:8000/v1"  # vLLM 服务地址（OpenAI 兼容端点）
    VLLM_EMBEDDING_MODEL: str = "bge-m3"  # vLLM 中部署的嵌入模型名称
    VLLM_API_KEY: str = "EMPTY"  # vLLM API Key（通常不需要，设置 EMPTY）
    
    # Chroma settings
    CHROMA_HOST: str = "localhost"
    CHROMA_PORT: int = 8002
    
    # 向量数据库配置
    VECTOR_DB_PROVIDER: str = "milvus"
    
    # Chroma 配置
    CHROMA_COLLECTION_NAME: str = "knowledge_base"
    
    # 向量存储类型配置
    VECTOR_STORE_TYPE: str = "milvus"

    # Milvus 配置
    MILVUS_HOST: str = "localhost"
    MILVUS_PORT: str = "19530"
    MILVUS_COLLECTION_NAME: str = "knowledge_cleaned"
    MILVUS_USERNAME: str = ""
    MILVUS_PASSWORD: str = ""
    
    # PDF文本文件根目录
    PDF_TXT_FILE_ROOT: str = str(ROOT_DIR.parent / "dataset" / "pdf_md_file")
    
    # RAG settings
    CHUNK_SIZE: int = 800
    CHUNK_OVERLAP: int = 100
    
    # 层级感知切分设置（招股书等结构化文档专用）
    HIERARCHY_CHUNK_SIZE: int = 1200
    HIERARCHY_CHUNK_OVERLAP: int = 200
    
    # 章节级别切分设置
    CHAPTER_MAX_CHARS: int = 8000
    
    # Email settings
    EMAIL_ENABLED: bool = False
    EMAIL_HOST: str = ""
    EMAIL_PORT: int = 587
    EMAIL_USERNAME: str = ""
    EMAIL_PASSWORD: str = ""
    EMAIL_FROM_ADDRESS: str = ""
    EMAIL_FROM_NAME: str = "RAGent Platform"
    EMAIL_USE_TLS: bool = True
    
    # Langfuse settings
    LANGFUSE_ENABLED: bool = False
    LANGFUSE_SECRET_KEY: str = ""
    LANGFUSE_PUBLIC_KEY: str = ""
    LANGFUSE_HOST: str = "http://localhost:3000"
    
    @property
    def DATABASE_URL(self) -> str:
        # 对密码进行URL编码，解决包含特殊字符（如@）的问题
        encoded_password = quote_plus(self.DB_PASSWORD)
        return f"mysql+asyncmy://{self.DB_USER}:{encoded_password}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
    
    class Config:
        env_file = str(ENV_FILE)  # 使用绝对路径
        env_file_encoding = "utf-8"
        case_sensitive = True
        extra = "ignore"  # 允许 .env 中有未在 Settings 中定义的字段，避免代码与配置不同步时启动失败

settings = Settings()

