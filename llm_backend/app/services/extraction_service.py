"""
知识图谱抽取服务 — 基于 LangExtract + XiaomiMimo 的招股书实体关系抽取

核心流程：
    文本 → LangExtract 实体抽取 → 后处理清洗 → Cypher 转换 → Neo4j 导入

使用方式:
    from app.services.extraction_service import ExtractionService

    service = ExtractionService()
    result = service.extract_and_import(text, company_name="...")
"""

import re
import sys
from pathlib import Path
from typing import Optional

# 确保 langextract 可导入
_langextract_root = Path(__file__).parent.parent.parent.parent / "langextract"
if str(_langextract_root) not in sys.path:
    sys.path.insert(0, str(_langextract_root))

from app.core.config import settings
from app.core.logger import get_logger
from app.rag.neo4j_client import get_neo4j_client
from app.services.neo4j_service import Neo4jService, get_neo4j_service

logger = get_logger("services.extraction_service")


# ============================================================================
# Prompt & Few-shot Examples
# ============================================================================

EXTRACTION_PROMPT = """
你是一个专业的招股书信息抽取助手。从以下招股意向书文本中抽取结构化实体。

【核心规则】
1. 所有实体必须是文本中明确出现的，不推理不猜测
2. "发行人" = 申请上市的公司（文档标题中第一家公司名）
3. 保荐机构/律师事务所/会计师事务所是中介机构，不是发行人！

【实体类型定义】(16种)

=== 发行主体 ===
- CompanyName: 发行人完整公司名称（含"股份有限公司"后缀）
- StockCode: 社会信用代码或股票代码（如"91341800153500065Q"）

=== 人物 ===
- LegalRepresentative: 发行人法定代表人（自然人，去"先生/女士"）
- ActualController: 实际控制人姓名（自然人）
- Shareholder: 持股5%以上的股东（自然人或机构，去"先生/女士"）
- KeyExecutive: 董事/监事/高管姓名（董事长、总经理、财务总监等，去称呼后缀）

=== 中介机构 ===
- Sponsor: 保荐机构/主承销商名称
- LawFirm: 律师事务所名称
- AccountingFirm: 会计师事务所名称

=== 关联企业 ===
- HistoricalCompany: 发行人的前身/历史名称（如"安徽黄山胶囊有限公司"）
- HoldingCompany: 控股股东控制的其他企业/参股公司
- Client: 发行人客户/下游制药企业名称
- Supplier: 发行人供应商名称
- Competitor: 同行业竞争对手名称

=== 产品与资本 ===
- Product: 发行人核心产品名称（如"明胶空心胶囊"、"肠溶明胶空心胶囊"）
- RegisteredCapital: 注册资本金额（含数字+单位，如"6,500万元"）

【注意事项】
- ⚠️ 国元证券是保荐机构，不是CompanyName！
- ⚠️ 人名去"先生"、"女士"后缀
- ⚠️ 注册资本必须含数字和单位
- ⚠️ Product 只抽发行人自己的产品，不要抽客户产品
- ⚠️ HistoricalCompany 必须是发行人的历史名称/前身
- 只抽取文中明确出现的，不推理不猜测

输出 JSON 数组，每个元素含 extraction_class 和 extraction_text
"""

# ============================================================================
# 后处理：清洗管道
# ============================================================================

# 保荐机构/中介黑名单
COMPANY_BLACKLIST = [
    "国元证券", "中信证券", "海通证券", "招商证券", "广发证券",
    "金杜律师事务所", "中伦律师事务所", "竞天公诚律师事务所",
    "普华永道", "安永", "德勤", "毕马威", "华普天健",
]


class ExtractionService:
    """知识图谱抽取服务 — 封装完整的抽取→清洗→导入管道"""

    def __init__(self, neo4j_service: Optional[Neo4jService] = None):
        self._neo4j_service = neo4j_service

    @property
    def neo4j(self) -> Neo4jService:
        if self._neo4j_service is None:
            self._neo4j_service = get_neo4j_service()
        return self._neo4j_service

    # ========================================================================
    # 步骤 1：实体抽取
    # ========================================================================

    def extract_entities(self, text: str) -> tuple:
        """
        使用 LangExtract + XiaomiMimo 抽取实体

        返回: (docs, all_extractions)
            - docs: LangExtract 原始结果
            - all_extractions: [(class_name, text), ...]
        """
        from langextract import extraction
        from langextract.core import data as le_data
        from langextract import prompt_validation as pv
        from langextract.providers.openai import OpenAILanguageModel

        # Few-shot 示例
        examples = [
            le_data.ExampleData(
                text=(
                    "安徽黄山胶囊股份有限公司首次公开发行股票招股意向书。"
                    "公司前身为安徽旌德黄山胶囊厂，后改制为安徽黄山胶囊有限公司。"
                    "法定代表人：余春明，实际控制人：余春明、余超彪。"
                    "注册资本：6,500万元。"
                    "保荐机构（主承销商）：国元证券股份有限公司。"
                    "律师事务所：国浩律师（北京）事务所。"
                    "审计机构：天健会计师事务所。"
                    "主要产品：明胶空心胶囊、肠溶明胶空心胶囊。"
                    "主要客户包括扬子江药业集团有限公司、云南白药集团股份有限公司。"
                    "公司持有旌德县兴业融资担保有限公司股权。"
                ),
                extractions=[
                    le_data.Extraction(extraction_class="CompanyName",         extraction_text="安徽黄山胶囊股份有限公司", char_interval=None),
                    le_data.Extraction(extraction_class="HistoricalCompany",    extraction_text="安徽黄山胶囊有限公司", char_interval=None),
                    le_data.Extraction(extraction_class="HistoricalCompany",    extraction_text="安徽旌德黄山胶囊厂", char_interval=None),
                    le_data.Extraction(extraction_class="LegalRepresentative", extraction_text="余春明", char_interval=None),
                    le_data.Extraction(extraction_class="ActualController",    extraction_text="余春明", char_interval=None),
                    le_data.Extraction(extraction_class="ActualController",    extraction_text="余超彪", char_interval=None),
                    le_data.Extraction(extraction_class="RegisteredCapital",   extraction_text="6,500万元", char_interval=None),
                    le_data.Extraction(extraction_class="Sponsor",             extraction_text="国元证券股份有限公司", char_interval=None),
                    le_data.Extraction(extraction_class="LawFirm",             extraction_text="国浩律师（北京）事务所", char_interval=None),
                    le_data.Extraction(extraction_class="AccountingFirm",      extraction_text="天健会计师事务所", char_interval=None),
                    le_data.Extraction(extraction_class="Product",             extraction_text="明胶空心胶囊", char_interval=None),
                    le_data.Extraction(extraction_class="Product",             extraction_text="肠溶明胶空心胶囊", char_interval=None),
                    le_data.Extraction(extraction_class="Client",              extraction_text="扬子江药业集团有限公司", char_interval=None),
                    le_data.Extraction(extraction_class="Client",              extraction_text="云南白药集团股份有限公司", char_interval=None),
                    le_data.Extraction(extraction_class="HoldingCompany",      extraction_text="旌德县兴业融资担保有限公司", char_interval=None),
                ]
            ),
            # 负向示例：保荐机构 ≠ 发行人
            le_data.ExampleData(
                text=(
                    "保荐机构（主承销商）：国元证券股份有限公司。"
                    "保荐人承诺因其为发行人制作的文件有虚假记载，给投资者造成损失的，将先行赔偿投资者损失。"
                    "发行人律师为国浩律师（北京）事务所。"
                ),
                extractions=[
                    le_data.Extraction(extraction_class="Sponsor", extraction_text="国元证券股份有限公司", char_interval=None),
                    le_data.Extraction(extraction_class="LawFirm", extraction_text="国浩律师（北京）事务所", char_interval=None),
                ]
            ),
        ]

        logger.info(f"开始实体抽取，文本长度: {len(text)} 字符，模型: {settings.MIMO_MODEL}")

        # 创建模型（max_workers=1 避免 429 限流）
        model = OpenAILanguageModel(
            model_id=settings.MIMO_MODEL,
            api_key=settings.MIMO_API_KEY,
            base_url=settings.MIMO_BASE_URL,
            temperature=0.1,
            max_workers=1,
        )

        result = extraction.extract(
            text_or_documents=text,
            prompt_description=EXTRACTION_PROMPT,
            examples=examples,
            model=model,
            extraction_passes=1,
            prompt_validation_level=pv.PromptValidationLevel.OFF,
            show_progress=False,
        )

        # 解析结果
        docs = result if isinstance(result, list) else [result]
        all_extractions = []

        for doc in docs:
            for ext in getattr(doc, 'extractions', []):
                cn = getattr(ext, 'extraction_class', None)
                txt = getattr(ext, 'extraction_text', None)
                if cn and txt:
                    all_extractions.append((cn, txt))

        # 统计
        counts = {}
        for cn, _ in all_extractions:
            counts[cn] = counts.get(cn, 0) + 1

        logger.info(f"抽取完成: {len(all_extractions)} 个实体, 分布: {counts}")

        return docs, all_extractions

    # ========================================================================
    # 步骤 2：后处理清洗
    # ========================================================================

    def clean_company_name(self, text: str) -> Optional[str]:
        """
        清洗公司名：
        - 去除英文后缀
        - 过滤黑名单
        """
        text = text.strip()

        # 去除英文后缀
        text = re.sub(r'[A-Z][A-Z\s,.]+CO\.,?\s*LTD\.?', '', text)
        text = re.sub(r'\([A-Z\s,./]+\)', '', text)
        text = text.strip()

        # 黑名单过滤
        for keyword in COMPANY_BLACKLIST:
            if keyword in text:
                logger.warning(f"过滤黑名单公司名: '{text}' 匹配 '{keyword}'")
                return None
        return text

    def clean_person_name(self, text: str) -> str:
        """清洗人名：去掉先生/女士等称呼后缀"""
        text = text.strip()
        for suffix in ["先生", "女士", "同志", "阁下"]:
            text = re.sub(rf'\s*{suffix}\s*$', '', text)
        return text.strip()

    def normalize_capital(self, text: str) -> str:
        """注册资本标准化：去掉千分位逗号"""
        text = text.strip()
        text = re.sub(r'(\d),(\d)', r'\1\2', text)
        return text

    def post_process(self, all_extractions: list[tuple]) -> list[tuple]:
        """
        后处理管道：清洗 → 标准化 → 去重

        返回: [(class_name, text), ...]
        """
        logger.info(f"后处理开始，输入 {len(all_extractions)} 个实体")

        cleaned = []
        seen = set()
        stats = {"filtered": 0, "cleaned_person": 0, "cleaned_capital": 0, "dedup": 0}

        person_types = {"LegalRepresentative", "Shareholder", "ActualController", "KeyExecutive"}

        for cn, txt in all_extractions:
            if not txt:
                continue

            # 公司名清洗
            if cn == "CompanyName":
                cleaned_txt = self.clean_company_name(txt)
                if cleaned_txt is None:
                    stats["filtered"] += 1
                    continue
                txt = cleaned_txt

            # 人名清洗
            if cn in person_types:
                cleaned_txt = self.clean_person_name(txt)
                if cleaned_txt != txt:
                    stats["cleaned_person"] += 1
                    txt = cleaned_txt

            # 注册资本标准化
            if cn == "RegisteredCapital":
                cleaned_txt = self.normalize_capital(txt)
                if cleaned_txt != txt:
                    stats["cleaned_capital"] += 1
                    txt = cleaned_txt

            # 全局去重
            key = (cn, txt)
            if key in seen:
                stats["dedup"] += 1
                continue
            seen.add(key)

            cleaned.append((cn, txt))

        logger.info(
            f"后处理完成: {len(cleaned)} 个有效实体 "
            f"(过滤{stats['filtered']}, 清洗人名{stats['cleaned_person']}, "
            f"标准化{stats['cleaned_capital']}, 去重{stats['dedup']})"
        )

        return cleaned

    # ========================================================================
    # 步骤 3：转换为 Cypher 并导入
    # ========================================================================

    def convert_to_cypher(self, cleaned_extractions: list[tuple]) -> tuple:
        """
        将清洗后的实体列表转换为 Cypher 语句

        返回: (company_name, cypher_statements, entity_dict)
        """
        entities = {}  # {class_name: [text, ...]}

        for cn, txt in cleaned_extractions:
            if cn == "Relation":
                continue
            if cn not in entities:
                entities[cn] = []
            entities[cn].append(txt)

        company_names = entities.get("CompanyName", [])
        company_name = company_names[0] if company_names else "Unknown"

        statements = []
        safe_company = company_name.replace("'", "\\'")

        # 创建所有实体节点
        for class_name, texts in entities.items():
            for text in set(texts):
                safe = text.replace("'", "\\'")
                statements.append(
                    f"MERGE (n:`{class_name}` {{name: '{safe}'}}) "
                    f"SET n.source='prospectus';"
                )

        # 创建关系（默认映射）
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

        logger.info(f"生成 {len(statements)} 条 Cypher 语句 (公司: {company_name})")

        return company_name, statements, entities

    def import_cypher(self, statements: list[str]) -> dict:
        """导入 Cypher 到 Neo4j"""
        return self.neo4j.import_cypher_batch(statements)

    # ========================================================================
    # 完整管道：一键抽取 → 清洗 → 导入
    # ========================================================================

    def extract_and_import(self, text: str) -> dict:
        """
        完整管道：文本 → 抽取 → 后处理 → 导入 Neo4j

        返回:
            {
                "success": bool,
                "company": str,
                "entity_count": int,
                "cypher_count": int,
                "import_result": {...},
                "entity_distribution": {...},
                "error": str | None,
            }
        """
        try:
            # 步骤 1：抽取
            _, all_extractions = self.extract_entities(text)
            if not all_extractions:
                return {
                    "success": False,
                    "error": "未抽取到任何实体",
                    "company": "N/A",
                    "entity_count": 0,
                }

            # 步骤 2：后处理
            cleaned = self.post_process(all_extractions)
            if not cleaned:
                return {
                    "success": False,
                    "error": "后处理后无有效实体",
                    "company": "N/A",
                    "entity_count": 0,
                }

            # 统计分布
            distribution = {}
            for cn, _ in cleaned:
                distribution[cn] = distribution.get(cn, 0) + 1

            # 步骤 3：转 Cypher
            company_name, statements, _ = self.convert_to_cypher(cleaned)

            # 步骤 4：导入
            import_result = self.import_cypher(statements)

            return {
                "success": import_result.get("success", 0) > 0,
                "company": company_name,
                "entity_count": len(cleaned),
                "cypher_count": len(statements),
                "import_result": import_result,
                "entity_distribution": distribution,
                "error": None,
            }

        except Exception as e:
            logger.error(f"抽取导入管道失败: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e),
                "company": "N/A",
                "entity_count": 0,
            }


# ============================================================================
# 模块级单例
# ============================================================================
_extraction_service_instance: Optional[ExtractionService] = None


def get_extraction_service() -> ExtractionService:
    """获取全局 ExtractionService 单例"""
    global _extraction_service_instance
    if _extraction_service_instance is None:
        _extraction_service_instance = ExtractionService()
        logger.info("ExtractionService 单例已初始化")
    return _extraction_service_instance
