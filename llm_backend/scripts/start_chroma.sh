#!/bin/bash
# 脚本：启动 Chroma 服务

VECTOR_DB_DIR="./dataset/vector_db/chroma"

echo "📁 确保向量数据库目录存在..."
mkdir -p $VECTOR_DB_DIR

echo "🚀 启动 Chroma 向量数据库服务..."
chroma run --path $VECTOR_DB_DIR --host 0.0.0.0 --port 8001