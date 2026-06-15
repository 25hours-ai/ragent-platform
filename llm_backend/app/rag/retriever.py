# 如果文件不存在，创建一个基本的Retriever类用于测试
from typing import List, Dict, Any, Optional, Literal
from .embedding.factory import create_embedding_provider
from .vector_store import VectorStore
from .splitter import extract_chapter_filter
from ..core.logger import get_logger

logger = get_logger('rag.retriever')

class Retriever:
    """文档检索器"""
    
    def __init__(self):
        """初始化检索器"""
        logger.info("初始化检索器")
        self.embedding_provider = create_embedding_provider()
        self.vector_store = VectorStore(embedding_provider=self.embedding_provider)
    
    def search(self, query: str, k: int = 10, filter: Optional[Dict[str, Any]] = None, 
               search_type: Literal['basic', 'hybrid', 'adaptive'] = 'basic') -> List[str]:
        """
        搜索相关文档，支持多种检索策略
        
        自动从查询中提取章节关键词，优先在相关章节中检索，
        结果不足时补充无过滤搜索结果。
        
        Args:
            query: 查询字符串
            k: 返回结果数量
            filter: 元数据过滤条件（可选）
            search_type: 检索策略类型，可选 'basic', 'hybrid', 'adaptive'
            
        Returns:
            相关文档列表
        """
        logger.info(f"执行{search_type}文档检索，查询: {query[:100]}...")
        
        # 自动提取章节过滤条件
        chapter_filter = extract_chapter_filter(query)
        combined_filter = self._merge_filters(filter, chapter_filter)
        
        logger.debug(f"检索参数: query_length={len(query)}, k={k}, "
                     f"filter={filter}, chapter_filter={chapter_filter}")
        
        # 如果有章节过滤条件且调用方未指定过滤，采用"先过滤后补充"策略
        if chapter_filter and not filter:
            # 第一轮：带章节过滤搜索，扩大搜索范围以弥补过滤损失
            filtered_results = self._do_search(
                query, k=max(k, 8), filter=combined_filter, search_type=search_type
            )
            logger.info(f"章节过滤检索返回 {len(filtered_results)} 个结果")
            
            # 过滤结果足够（≥ k/2），直接返回
            if len(filtered_results) >= k // 2:
                return filtered_results[:k]
            
            # 第二轮：结果不足，补充无过滤搜索
            logger.info(f"章节过滤结果不足({len(filtered_results)}/{k})，补充无过滤搜索")
            fallback_results = self._do_search(query, k=k, filter=None, search_type=search_type)
            
            # 去重合并
            seen = set(filtered_results)
            for r in fallback_results:
                if r not in seen:
                    filtered_results.append(r)
                    seen.add(r)
                    if len(filtered_results) >= k:
                        break
            
            logger.info(f"合并后返回 {len(filtered_results)} 个结果")
            return filtered_results[:k]
        
        # 无章节过滤条件，正常搜索
        return self._do_search(query, k=k, filter=combined_filter, search_type=search_type)
    
    def _do_search(self, query: str, k: int, filter: Optional[Dict[str, Any]], 
                   search_type: str) -> List[str]:
        """实际执行搜索"""
        if search_type == 'hybrid':
            results = self.vector_store.hybrid_search(query, k=k, filter=filter)
        elif search_type == 'adaptive':
            results = self.vector_store.adaptive_search(query, k=k, filter=filter)
        else:
            if filter:
                results = self.vector_store.similarity_search_with_metadata_filter(query, filter=filter, k=k)
            else:
                results = self.vector_store.similarity_search(query, k=k)
        
        documents = [doc.page_content for doc in results] if results else []
        logger.debug(f"检索完成，返回 {len(documents)} 个结果")
        return documents
    
    def _merge_filters(self, filter1: Optional[Dict], filter2: Optional[Dict]) -> Optional[Dict]:
        """合并两个过滤条件"""
        if not filter1 and not filter2:
            return None
        if not filter1:
            return filter2
        if not filter2:
            return filter1
        return {'$and': [filter1, filter2]}

    def hybrid_search(self, query: str, k: int = 10, filter: Optional[Dict[str, Any]] = None) -> List[str]:
        """
        使用混合检索策略搜索相关文档
        
        Args:
            query: 查询字符串
            k: 返回结果数量
            filter: 元数据过滤条件（可选）
            
        Returns:
            相关文档列表
        """
        logger.info(f"执行混合检索，查询: {query[:100]}...")
        
        # 调用向量存储的混合检索方法
        results = self.vector_store.hybrid_search(query, k=k, filter=filter)
        
        # 提取文档内容
        documents = [doc.page_content for doc in results] if results else []
        logger.debug(f"混合检索完成，返回 {len(documents)} 个结果")
        return documents

    def adaptive_search(self, query: str, k: int = 10, filter: Optional[Dict[str, Any]] = None) -> List[str]:
        """
        使用自适应检索策略搜索相关文档
        
        Args:
            query: 查询字符串
            k: 返回结果数量
            filter: 元数据过滤条件（可选）
            
        Returns:
            相关文档列表
        """
        logger.info(f"执行自适应检索，查询: {query[:100]}...")
        
        # 调用向量存储的自适应检索方法
        results = self.vector_store.adaptive_search(query, k=k, filter=filter)
        
        # 提取文档内容
        documents = [doc.page_content for doc in results] if results else []
        logger.debug(f"自适应检索完成，返回 {len(documents)} 个结果")
        return documents

    def search_with_metadata_filter(self, query: str, filter: Dict[str, Any], k: int = 10) -> List[str]:
        """
        使用元数据过滤条件搜索相关文档
        
        Args:
            query: 查询字符串
            filter: 元数据过滤条件
            k: 返回结果数量
            
        Returns:
            过滤后的相关文档列表
        """
        logger.info(f"执行带元数据过滤的文档检索，查询: {query[:100]}...")
        logger.info(f"元数据过滤条件: {filter}")
        logger.debug(f"检索参数: query_length={len(query)}, k={k}")
        
        # 调用向量存储的带过滤搜索方法
        results = self.vector_store.similarity_search_with_metadata_filter(query, filter=filter, k=k)
        
        # 提取文档内容
        documents = [doc.page_content for doc in results] if results else []
        logger.debug(f"带元数据过滤的检索完成，返回 {len(documents)} 个结果")
        return documents
    
    def _extract_doc_metadata(self, doc, score: float = 0.0) -> Dict[str, Any]:
        """
        从 Document 对象提取结构化元数据
        
        Args:
            doc: LangChain Document 对象
            score: 相关性分数（可选）
            
        Returns:
            结构化元数据字典
        """
        meta = doc.metadata if hasattr(doc, 'metadata') else {}
        return {
            "content_preview": (doc.page_content[:200] + "...") if hasattr(doc, 'page_content') and len(doc.page_content) > 200 else (doc.page_content if hasattr(doc, 'page_content') else ""),
            "score": round(score, 2) if score else round(getattr(doc, 'score', 0.0), 2),
            "source": meta.get("source", ""),
            "file_name": meta.get("file_name", meta.get("source", "").split("/")[-1] if meta.get("source") else ""),
            "file_type": meta.get("file_type", ""),
            "company_name": meta.get("company_name", ""),
            "chapter": meta.get("chapter", meta.get("chapter_path", "")),
            "business_type": meta.get("business_type", ""),
            "total_pages": meta.get("total_pages", 0),
            "chunk_id": meta.get("id", str(meta.get("chunk_index", ""))),
            "title": meta.get("title", ""),
        }
    
    def search_raw(self, query: str, k: int = 10, filter: Optional[Dict[str, Any]] = None,
                   search_type: Literal['basic', 'hybrid', 'adaptive'] = 'basic') -> List[Any]:
        """
        搜索并返回原始 Document 对象列表（保留完整 metadata）
        
        Args:
            query: 查询字符串
            k: 返回结果数量
            filter: 元数据过滤条件（可选）
            search_type: 检索策略类型
            
        Returns:
            Document 对象列表
        """
        logger.info(f"执行原始文档检索，查询: {query[:100]}...")
        
        if search_type == 'hybrid':
            results = self.vector_store.hybrid_search(query, k=k, filter=filter)
        elif search_type == 'adaptive':
            results = self.vector_store.adaptive_search(query, k=k, filter=filter)
        else:
            if filter:
                results = self.vector_store.similarity_search_with_metadata_filter(query, filter=filter, k=k)
            else:
                results = self.vector_store.similarity_search(query, k=k)
        
        logger.debug(f"原始检索完成，返回 {len(results) if results else 0} 个 Document 对象")
        return results if results else []