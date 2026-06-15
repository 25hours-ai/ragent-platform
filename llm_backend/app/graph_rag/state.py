from typing import Annotated, Dict, Any, List, Optional
from typing_extensions import TypedDict
from langgraph.graph import MessagesState

class GraphState(MessagesState):
    """
    GraphRAG的状态定义
    """
    # 处理类型
    processing_type: str
    
    # 检索到的上下文
    context: str
    
    # 查询结果
    query_result: str
    
    # 用户ID
    user_id: str
    
    # 会话ID
    conversation_id: str
    
    # 错误信息
    error: str
    
    # 意图数据
    intent_data: Dict[str, Any]
    
    # 生成的响应
    response: str
    
    # 检索元数据（v2.3 新增 — 用于前端展示召回信息）
    retrieved_docs: List[Dict[str, Any]]   # 检索到的文档列表（含 metadata 摘要）
    retrieval_strategy: str                # 检索策略：hybrid / hyde / company_specific / basic
    retrieval_count: int                   # 实际检索到的文档数

    # Neo4j 知识图谱上下文（v2.4 新增 — KG 增强检索）
    kg_context: str                        # 序列化的图谱结构化信息
    kg_company_name: Optional[str]         # 匹配到的公司名称（None = 未匹配）