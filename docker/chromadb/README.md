# ChromaDB Docker 部署

这个目录包含了使用 Docker Compose 部署 ChromaDB 向量数据库的配置文件。

## 目录结构

```
chromadb/
├── docker-compose.yml    # Docker Compose 配置文件
└── README.md            # 说明文档
```

## 使用方法

### 启动 ChromaDB 服务

```bash
# 在当前目录下执行
docker-compose up -d
```

为了更好地在 Docker Desktop 中组织和识别服务，您也可以使用项目名称参数：

```bash
# 使用指定的项目名称启动服务
docker-compose -p ragent-platform up -d
```

### 停止 ChromaDB 服务

```bash
docker-compose down
```

### 查看 ChromaDB 服务状态

```bash
docker-compose ps
```

## 配置说明

### docker-compose.yml

- 使用 `chromadb/chroma:latest` 镜像
- 容器名称为 `chromadb`
- 端口映射：将主机的 8002 端口映射到容器的 8000 端口
- 环境变量配置：
  - `CHROMA_SERVER_HOST`: 服务监听地址
  - `CHROMA_SERVER_HTTP_PORT`: 服务端口
  - `CHROMA_DB_IMPL`: 数据库实现方式
  - `CHROMA_DB_PATH`: 数据库存储路径
  - `LOG_LEVEL`: 日志级别
  - `PYTHONUNBUFFERED`: Python 输出缓冲区设置
- 数据持久化：使用 `./data` 目录存储数据
- 启动命令：指定运行参数

## 访问服务

启动服务后，可以通过以下地址访问 ChromaDB：

```
http://localhost:8002
```

API 文档可以在以下地址访问：

```
http://localhost:8002/docs
```

## 数据持久化

ChromaDB 的数据存储在 `./data` 目录中，该目录被挂载到容器的 `/chromadb/data` 路径。即使容器被删除，数据也会保留。

## 常见问题和解决方案

### 1. JSONDecodeError: str is not valid UTF-8 错误

当尝试获取包含非标准 UTF-8 字符的文档时，可能会出现此错误。解决方案请参考 [ENCODING_FIX.md](file:///e:/00_25HLab/RAGent-Platform/docker/chromadb/ENCODING_FIX.md) 文档或使用 [fix_encoding_issue.py](file:///e:/00_25HLab/RAGent-Platform/docker/chromadb/fix_encoding_issue.py) 脚本。

### 2. get_or_create_collection 操作缓慢

如果 `get_or_create_collection` 操作耗时超过一分钟，请参考 [PERFORMANCE_OPTIMIZATION.md](file:///e:/00_25HLab/RAGent-Platform/docker/chromadb/PERFORMANCE_OPTIMIZATION.md) 文档进行优化。

### 3. 考虑使用其他向量数据库

如果 ChromaDB 持续出现性能问题，可以考虑迁移到其他向量数据库。详细信息请参考 [VECTOR_DB_ALTERNATIVES.md](./docker/chromadb/VECTOR_DB_ALTERNATIVES.md)。

## 数据迁移

### 迁移到 Milvus

如果您决定迁移到 Milvus，可以使用 [migrate_to_milvus.py](./docker/chromadb/migrate_to_milvus.py) 脚本将数据从 ChromaDB 迁移到 Milvus：

1. 确保 ChromaDB 和 Milvus 都在运行
2. 运行迁移脚本：
   ```bash
   python docker/chromadb/migrate_to_milvus.py
   ```

脚本将自动完成以下操作：
- 连接到 ChromaDB 和 Milvus
- 读取 ChromaDB 中的所有数据
- 在 Milvus 中创建相应的集合
- 将数据迁移到 Milvus

## 自定义配置

### 修改端口

如果需要更改端口，请修改 [docker-compose.yml](./docker/chromadb/docker-compose.yml) 中的 `ports` 部分：

```yaml
ports:
  - "8003:8000"  # 将主机的 8003 端口映射到容器的 8000 端口
```

### 修改数据存储路径

可以修改 `volumes` 部分来更改数据存储路径：

```yaml
volumes:
  - /your/local/path:/chromadb/data
```

## 故障排除

### 服务无法启动

1. 检查端口是否被占用：
   ```bash
   netstat -an | grep 8002
   ```

2. 检查 Docker 是否正常运行：
   ```bash
   docker info
   ```

### 数据问题

如果遇到数据相关问题，可以尝试删除 `data` 目录并重新启动服务：

```bash
# 停止服务
docker-compose down

# 删除数据目录
rm -rf ./data

# 启动服务
docker-compose up -d
```

注意：这将删除所有已存储的向量数据。

## 参考资料

- [ChromaDB 官方文档](https://docs.trychroma.com/)
- [ChromaDB GitHub 仓库](https://github.com/chroma-core/chroma)