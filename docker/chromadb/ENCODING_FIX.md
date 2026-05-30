# ChromaDB 编码问题解决方案

当使用 ChromaDB 时，可能会遇到以下错误：

```
JSONDecodeError: str is not valid UTF-8: surrogates not allowed
```

这个错误通常是由于文档中包含非标准 UTF-8 字符导致的。以下是几种解决方案：

## 问题分析

错误发生在尝试获取包含非 UTF-8 编码字符的文档时，特别是在以下操作中：

```python
results = collection.get(include=["documents", "embeddings"])
```

## 解决方案

### 1. 预处理文档内容

在将文档添加到 ChromaDB 之前，清理文档内容：

```python
import unicodedata

def clean_text(text):
    """
    清理文本中的非标准字符
    """
    # 规范化 Unicode 字符
    text = unicodedata.normalize('NFKD', text)
    
    # 移除或替换代理对字符
    cleaned_text = ""
    for char in text:
        if not (0xD800 <= ord(char) <= 0xDFFF):  # 不是代理对字符
            cleaned_text += char
        else:
            cleaned_text += "?"  # 用问号替换无法识别的字符
    
    # 确保文本是有效的 UTF-8
    try:
        cleaned_text.encode('utf-8')
    except UnicodeEncodeError:
        # 如果仍然有问题，使用错误处理策略
        cleaned_text = cleaned_text.encode('utf-8', errors='replace').decode('utf-8')
    
    return cleaned_text

# 使用示例
documents = ["有问题的文档内容包含特殊字符"]
cleaned_documents = [clean_text(doc) for doc in documents]
```

### 2. 修改 ChromaDB 客户端配置

在初始化 ChromaDB 客户端时添加错误处理：

```python
from chromadb import HttpClient
import orjson

class SafeHttpClient(HttpClient):
    """
    安全的 HTTP 客户端，处理编码问题
    """
    def _request(self, method, url, **kwargs):
        try:
            response = self._session.request(method, url, **kwargs)
            self._raise_chroma_error(response)
            # 使用错误处理方式解析 JSON
            return orjson.loads(response.text.encode('utf-8', errors='replace'))
        except Exception as e:
            print(f"请求错误: {e}")
            # 返回空结果或默认值
            return {"ids": [], "embeddings": [], "metadatas": [], "documents": []}

# 使用安全客户端
chroma_client = SafeHttpClient(host='localhost', port=8002)
collection = chroma_client.get_or_create_collection(name="knowledge_base")
```

### 3. 分批获取数据

如果整个集合太大导致问题，可以分批获取数据：

```python
def safe_get_collection_data(collection, batch_size=100):
    """
    安全地获取集合数据，分批处理以避免编码问题
    """
    try:
        # 先尝试获取所有 ID
        all_ids = collection.get(include=[])["ids"]
        print(f"总共有 {len(all_ids)} 个文档")
        
        all_results = {
            "ids": [],
            "documents": [],
            "embeddings": [],
            "metadatas": []
        }
        
        # 分批获取数据
        for i in range(0, len(all_ids), batch_size):
            batch_ids = all_ids[i:i + batch_size]
            try:
                batch_results = collection.get(
                    ids=batch_ids,
                    include=["documents", "embeddings", "metadatas"]
                )
                
                # 合并结果
                all_results["ids"].extend(batch_results["ids"])
                all_results["documents"].extend(batch_results["documents"] if batch_results["documents"] else [])
                all_results["embeddings"].extend(batch_results["embeddings"] if batch_results["embeddings"] else [])
                all_results["metadatas"].extend(batch_results["metadatas"] if batch_results["metadatas"] else [])
                
                print(f"已处理 {min(i + batch_size, len(all_ids))}/{len(all_ids)} 个文档")
                
            except Exception as batch_error:
                print(f"处理批次 {i//batch_size + 1} 时出错: {batch_error}")
                # 跳过这个批次，继续处理下一个
                continue
                
        return all_results
        
    except Exception as e:
        print(f"获取集合数据时出错: {e}")
        return {"ids": [], "documents": [], "embeddings": [], "metadatas": []}

# 使用示例
# results = safe_get_collection_data(collection)
```

### 4. 检查和修复现有数据

创建一个脚本来检查和修复现有集合中的问题：

```python
def check_and_fix_collection_encoding(collection):
    """
    检查并修复集合中的编码问题
    """
    print("开始检查集合编码问题...")
    
    try:
        # 获取所有 ID
        all_data = collection.get(include=[])
        all_ids = all_data["ids"]
        
        print(f"检查 {len(all_ids)} 个文档...")
        
        problematic_ids = []
        
        # 检查每个文档
        for i, doc_id in enumerate(all_ids):
            try:
                # 尝试获取单个文档
                doc_data = collection.get(ids=[doc_id], include=["documents"])
                if i % 100 == 0:
                    print(f"已检查 {i+1}/{len(all_ids)} 个文档")
            except Exception as e:
                print(f"文档 {doc_id} 存在编码问题: {e}")
                problematic_ids.append(doc_id)
                
        print(f"发现 {len(problematic_ids)} 个有问题的文档")
        
        # 尝试修复问题文档
        if problematic_ids:
            print("尝试修复问题文档...")
            for doc_id in problematic_ids:
                try:
                    # 获取文档的元数据（通常不受编码问题影响）
                    metadata = collection.get(ids=[doc_id], include=["metadatas"])["metadatas"][0]
                    
                    # 删除问题文档
                    collection.delete(ids=[doc_id])
                    
                    # 重新添加文档（需要有原始内容来源）
                    print(f"文档 {doc_id} 已删除，需要重新添加")
                    
                except Exception as fix_error:
                    print(f"修复文档 {doc_id} 时出错: {fix_error}")
                    
        print("编码问题检查完成")
        
    except Exception as e:
        print(f"检查过程中出错: {e}")

# 使用示例
# check_and_fix_collection_encoding(collection)
```

### 5. 预防措施

在添加文档到 ChromaDB 之前，始终进行编码检查：

```python
def add_documents_safely(collection, ids, documents, metadatas=None):
    """
    安全地添加文档到集合中
    """
    # 清理文档内容
    cleaned_documents = []
    for doc in documents:
        if isinstance(doc, str):
            # 清理字符串
            cleaned_doc = doc.encode('utf-8', errors='replace').decode('utf-8')
            cleaned_documents.append(cleaned_doc)
        else:
            cleaned_documents.append(str(doc))
    
    # 添加到集合
    try:
        collection.add(
            ids=ids,
            documents=cleaned_documents,
            metadatas=metadatas
        )
        print(f"成功添加 {len(ids)} 个文档")
    except Exception as e:
        print(f"添加文档时出错: {e}")
```

## 长期建议

1. **数据预处理**：在将任何文本添加到向量数据库之前，始终进行编码清理
2. **定期检查**：定期运行检查脚本以发现和修复编码问题
3. **考虑迁移**：如果 ChromaDB 持续出现性能和编码问题，考虑迁移到其他向量数据库如 Milvus 或 Qdrant

通过这些方法，应该能够解决 ChromaDB 中的编码问题，并确保系统稳定运行。