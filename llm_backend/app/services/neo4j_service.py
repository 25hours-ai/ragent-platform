"""
Neo4j 知识图谱服务 — 业务层面的图谱操作

依赖：
- app.rag.neo4j_client.Neo4jClient  (底层连接)
- app.core.config.settings           (配置)
"""

from typing import Optional

from app.rag.neo4j_client import Neo4jClient, get_neo4j_client
from app.core.logger import get_logger

logger = get_logger("services.neo4j_service")


class Neo4jService:
    """Neo4j 知识图谱业务服务"""

    def __init__(self, client: Optional[Neo4jClient] = None):
        self._client = client

    @property
    def client(self) -> Neo4jClient:
        if self._client is None:
            self._client = get_neo4j_client()
        return self._client

    # ========================================================================
    # 图谱查询
    # ========================================================================

    def get_statistics(self) -> dict:
        """获取图谱统计：节点数、关系数、实体类型分布"""
        stats = self.client.get_stats()

        # 安全提取计数字段（get_stats 返回 list[dict] 或 error dict）
        def _safe_count(stats_key: str, field: str = "total") -> int:
            val = stats.get(stats_key)
            if val is None:
                return 0
            if isinstance(val, list) and len(val) > 0 and isinstance(val[0], dict):
                return val[0].get(field, 0)
            return 0

        total_nodes = _safe_count("nodes")
        total_relations = _safe_count("relations")

        # 按实体类型统计数量
        label_counts = {}
        try:
            labels_val = stats.get("labels", {})
            if isinstance(labels_val, dict) and "labels" in labels_val:
                labels_list = labels_val.get("labels", [])
                for label in labels_list:
                    if label:
                        count_result = self.client.run_query(
                            f"MATCH (n:`{label}`) RETURN count(n) AS cnt"
                        )
                        if count_result:
                            label_counts[label] = count_result[0].get("cnt", 0)
        except Exception as e:
            logger.warning(f"按实体类型统计失败: {e}")

        # 提取关系类型列表
        rel_types_val = stats.get("rel_types", {})
        rel_types = []
        if isinstance(rel_types_val, dict) and "types" in rel_types_val:
            rel_types = rel_types_val.get("types", [])

        return {
            "total_nodes": total_nodes,
            "total_relations": total_relations,
            "entity_types": label_counts,
            "relation_types": rel_types,
        }

    def search_companies(self, keyword: Optional[str] = None, limit: int = 50, offset: int = 0) -> dict:
        """搜索/列出公司"""
        if keyword:
            # 专用 CompanyName 搜索，避免其他实体类型挤掉公司名
            names = self.client.search_companies(keyword, limit=limit)
            companies = [{"name": n, "labels": ["CompanyName"]} for n in names]
        else:
            names = self.client.list_companies(limit=limit, offset=offset)
            companies = [{"name": n, "labels": ["CompanyName"]} for n in names]

        return {
            "companies": companies,
            "total": len(companies),
            "keyword": keyword,
        }

    def get_company_detail(self, company_name: str) -> dict:
        """获取公司详情及关联子图"""
        subgraph = self.client.get_company_subgraph(company_name, depth=1)

        # 按关系类型整理
        relations_by_type = {}
        for rel in subgraph.get("relations", []):
            rtype = rel.get("type", "UNKNOWN")
            if rtype not in relations_by_type:
                relations_by_type[rtype] = []
            # 找到关联的 target 节点
            target_node = next(
                (n for n in subgraph["nodes"] if n["id"] == rel.get("target")),
                None,
            )
            relations_by_type[rtype].append({
                "target_name": target_node["properties"].get("name", "?") if target_node else "?",
                "target_labels": target_node.get("labels", []) if target_node else [],
            })

        return {
            "company": company_name,
            "total_nodes": subgraph.get("total_nodes", 0),
            "total_relations": subgraph.get("total_relations", 0),
            "relations": relations_by_type,
            "error": subgraph.get("error"),
        }

    def search_entities(self, keyword: str, limit: int = 20) -> list[dict]:
        """模糊搜索任意实体"""
        return self.client.search_entities(keyword, limit=limit)

    def list_entities_by_type(self, label: str, limit: int = 50, offset: int = 0) -> dict:
        """按实体类型列出"""
        entities = self.client.get_entity_by_type(label, limit=limit, offset=offset)
        return {
            "label": label,
            "entities": entities,
            "total": len(entities),
        }

    # ========================================================================
    # 数据导入
    # ========================================================================

    def import_cypher_batch(self, statements: list[str]) -> dict:
        """批量导入 Cypher 语句"""
        return self.client.import_cypher_batch(statements)

    def import_extractions(
        self,
        company_name: str,
        entities: dict,  # {class_name: [text, ...]}
        relations: Optional[list[tuple]] = None,  # [(subject, rel_type, object), ...]
    ) -> dict:
        """
        将抽取的结构化实体/关系导入 Neo4j

        参数:
            company_name: 主体公司名
            entities: 实体字典，如 {"LegalRepresentative": ["张三"], ...}
            relations: 可选，自定义关系列表
        """
        statements = []

        # 1. 创建所有实体节点
        for class_name, texts in entities.items():
            for text in set(texts):  # 去重
                safe = text.replace("'", "\\'")
                statements.append(
                    f"MERGE (n:`{class_name}` {{name: '{safe}'}}) "
                    f"SET n.source='prospectus';"
                )

        # 2. 创建关系（使用默认映射）
        safe_company = company_name.replace("'", "\\'")

        rel_map = {
            "LegalRepresentative": "法定代表人",
            "ActualController": "实际控制人为",
            "Shareholder": "股东为",
            "KeyExecutive": "高管为",
            "Sponsor": "保荐机构为",
            "LawFirm": "法律顾问为",
            "AccountingFirm": "审计机构为",
            "RegisteredCapital": "注册资本为",
            "Product": "生产",
            "HistoricalCompany": "前身",
            "HoldingCompany": "控股",
            "Client": "供应给",
            "Supplier": "采购自",
            "Competitor": "竞争对手为",
            "StockCode": "社会信用代码",
        }

        for cn, rel_name in rel_map.items():
            for txt in entities.get(cn, []):
                safe_text = txt.replace("'", "\\'")
                statements.append(
                    f"MATCH (s:CompanyName {{name: '{safe_company}'}})\n"
                    f"MATCH (o:`{cn}` {{name: '{safe_text}'}})\n"
                    f"MERGE (s)-[r:`{rel_name}`]->(o)\n"
                    f"SET r.source = 'prospectus';"
                )

        # 3. 导入
        result = self.client.import_cypher_batch(statements)
        result["company"] = company_name
        return result

    # ========================================================================
    # 数据维护
    # ========================================================================

    def delete_company(self, company_name: str) -> dict:
        """删除指定公司的所有数据"""
        return self.client.delete_by_company(company_name)

    def clear_test_data(self) -> dict:
        """清理 source='prospectus' 的测试数据"""
        return self.client.delete_by_source("prospectus")


# ============================================================================
# 模块级单例
# ============================================================================
_neo4j_service_instance: Optional[Neo4jService] = None


def get_neo4j_service() -> Neo4jService:
    """获取全局 Neo4jService 单例"""
    global _neo4j_service_instance
    if _neo4j_service_instance is None:
        _neo4j_service_instance = Neo4jService()
        logger.info("Neo4jService 单例已初始化")
    return _neo4j_service_instance
