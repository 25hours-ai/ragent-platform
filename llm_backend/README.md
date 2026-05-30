# RAGent-Platform 后端服务

RAGent-Platform 是一个基于检索增强生成（RAG）的 AI 应用平台后端服务。

## 功能特性

- 基于 FastAPI 构建的高性能 API 服务
- 支持多种向量数据库（Chroma、Milvus）
- MySQL 数据库支持
- 模块化架构设计
- 异步数据库操作
- 环境变量配置

## 环境配置

### 向量数据库选择

平台支持多种向量数据库，可通过环境变量 `VECTOR_STORE_TYPE` 进行配置：

- `chroma` - 使用 Chroma 向量数据库
- `milvus` - 使用 Milvus 向量数据库（默认）

### Chroma 配置

当 `VECTOR_STORE_TYPE=chroma` 时，使用以下配置：

```env
CHROMA_HOST=localhost           # Chroma 服务主机地址
CHROMA_PORT=8002                # Chroma 服务端口
CHROMA_COLLECTION_NAME=knowledge_base  # 集合名称
```

### Milvus 配置

当 `VECTOR_STORE_TYPE=milvus` 时，使用以下配置：

```env
MILVUS_HOST=localhost           # Milvus 服务主机地址
MILVUS_PORT=19530               # Milvus 服务端口
MILVUS_COLLECTION_NAME=knowledge_base  # 集合名称
MILVUS_USERNAME=                # 用户名（可选）
MILVUS_PASSWORD=                # 密码（可选）
```

## 安装依赖

```bash
pip install -r requirements.txt
```

## 数据库初始化

```bash
python init_db.py
```

## 启动服务

```bash
python main.py
```

或者使用 uvicorn 直接启动：

```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```