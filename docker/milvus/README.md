# Milvus Docker 部署指南

Milvus 是一个高度可扩展的开源向量数据库，专为大规模向量相似性搜索设计。本文档将介绍如何使用 Docker Compose 快速部署 Milvus。

## 目录结构

```
milvus/
├── docker-compose.yml    # Docker Compose 配置文件
└── README.md            # 说明文档
```

## 部署步骤

### 1. 启动 Milvus 服务

```bash
# 在当前目录下执行
docker-compose up -d
```

首次启动可能需要几分钟时间来初始化所有服务。

为了更好地在 Docker Desktop 中组织和识别服务，您也可以使用项目名称参数：

```bash
# 使用指定的项目名称启动服务
docker-compose -p ragent-platform up -d
```

### 2. 检查服务状态

```bash
docker-compose ps
```

应该看到三个服务正在运行：
- milvus-etcd: 存储 Milvus 的元数据
- milvus-minio: 存储向量数据
- milvus-standalone: Milvus 服务本身

### 3. 停止 Milvus 服务

```bash
docker-compose down
```

## 连接信息

- Milvus 服务端口: 19530
- MinIO 控制台端口: 9001
- MinIO API 端口: 9000

## Python 客户端使用示例

```
# 安装 pymilvus
# pip install pymilvus

from pymilvus import connections, Collection, FieldSchema, CollectionSchema, DataType

# 连接到 Milvus
connections.connect("default", host="localhost", port="19530")

# 定义集合 schema
fields = [
    FieldSchema(name="id", dtype=DataType.INT64, is_primary=True, auto_id=True),
    FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=128),
    FieldSchema(name="text", dtype=DataType.VARCHAR, max_length=65535)
]

schema = CollectionSchema(fields, "示例集合")

# 创建集合
collection = Collection("example_collection", schema)

# 创建索引
index_params = {
    "index_type": "HNSW",
    "metric_type": "L2",
    "params": {"M": 8, "efConstruction": 64}
}

collection.create_index(field_name="embedding", index_params=index_params)

# 插入数据
import random
data = [
    [[random.random() for _ in range(128)] for _ in range(1000)],  # embeddings
    [f"文本内容 {i}" for i in range(1000)]  # texts
]

collection.insert(data)

# 搜索示例
collection.load()
search_params = {"metric_type": "L2", "params": {"ef": 64}}
results = collection.search(
    data=[[random.random() for _ in range(128)]],  # 查询向量
    anns_field="embedding",
    param=search_params,
    limit=10,
    output_fields=["text"]
)

for hits in results:
    for hit in hits:
        print(f"ID: {hit.id}, Distance: {hit.distance}, Text: {hit.entity.get('text')}")
```

## 性能优化建议

### 1. 硬件资源配置

```
# 在 docker-compose.yml 中添加资源限制
standalone:
  # ... 其他配置
  deploy:
    resources:
      limits:
        memory: 8G
      reservations:
        memory: 4G
```

### 2. 调整 Milvus 配置

创建 `milvus.yaml` 配置文件来自定义 Milvus 行为：

```
# 示例配置
queryNode:
  cacheSize: 4096 # 缓存大小 (MB)

dataCoord:
  segment:
    maxSize: 1024 # 段最大大小 (MB)
    
common:
  retentionDuration: 43200 # 数据保留时间 (秒)
```

然后在 docker-compose.yml 中挂载配置文件：

```
standalone:
  # ... 其他配置
  volumes:
    - ${DOCKER_VOLUME_DIRECTORY:-.}/volumes/milvus:/var/lib/milvus
    - ./milvus.yaml:/milvus/configs/milvus.yaml
```

## 故障排除

### 1. 服务启动失败

检查日志：
```bash
docker-compose logs -f
```

### 2. 连接被拒绝

确保端口 19530 没有被其他服务占用：
```bash
netstat -an | grep 19530
```

### 3. 性能问题

- 检查 Docker 资源分配是否充足
- 确认索引类型和参数是否合适
- 考虑使用 GPU 版本（如果硬件支持）

## 数据持久化

Milvus 数据存储在以下目录中：
- `${DOCKER_VOLUME_DIRECTORY:-.}/volumes/etcd`: 存储元数据
- `${DOCKER_VOLUME_DIRECTORY:-.}/volumes/minio`: 存储向量数据
- `${DOCKER_VOLUME_DIRECTORY:-.}/volumes/milvus`: 存储其他数据

这些数据在容器重启后会保留。

## 参考资料

- [Milvus 官方文档](https://milvus.io/docs)
- [Milvus GitHub 仓库](https://github.com/milvus-io/milvus)
- [PyMilvus 文档](https://milvus.io/api-reference/pymilvus/v2.4.x/About.md)