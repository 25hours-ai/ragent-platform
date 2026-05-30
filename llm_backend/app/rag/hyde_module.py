import logging
from typing import List, Dict, Any, Optional, Set, Tuple
import re
import time
import threading
from functools import wraps
import jieba

logger = logging.getLogger(__name__)

# 超时装饰器
def timeout(seconds=10, default=None):
    """函数执行超时装饰器"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            result = [default]
            exception = [None]
            
            def target():
                try:
                    result[0] = func(*args, **kwargs)
                except Exception as e:
                    exception[0] = e
            
            thread = threading.Thread(target=target)
            thread.daemon = True
            thread.start()
            thread.join(seconds)
            
            if thread.is_alive():
                logger.warning(f"函数 {func.__name__} 执行超时（{seconds}秒）")
                return default
            
            if exception[0]:
                raise exception[0]
            
            return result[0]
        return wrapper
    return decorator

class LightweightHyDEGenerator:
    """
    轻量级HyDE生成器，减少对LLM的依赖，提高性能
    """
    
    def __init__(self, llm=None):
        """
        初始化轻量级HyDE生成器
        
        Args:
            llm: 语言模型实例（可选）
        """
        self.llm = llm
        # 预定义的模板，用于生成检索增强词
        self.query_templates = {
            'company_background': [
                "{company_name} 的 {aspect} 相关信息包括",
                "关于 {company_name} 的 {aspect}，招股书显示",
                "{company_name} 在 {aspect} 方面的情况是",
                "{company_name} 的 {aspect} 具体数据如下",
                "根据公司资料，{company_name} 的 {aspect} 信息为",
                "{company_name} {aspect} 详细情况",
                "{company_name} 的 {aspect} 分析",
                "{company_name} {aspect} 具体内容"
            ],
            'financial_data': [
                "{company_name} {year}年的 {metric} 数据显示",
                "根据财务报表，{company_name} {year}年的 {metric} 为",
                "{company_name} 的 {metric} 相关财务指标包括",
                "{company_name} {year}年度 {metric} 具体数值",
                "{company_name} {metric} 同比增长率数据",
                "{company_name} 近三年 {metric} 变化趋势",
                "{company_name} {metric} 行业对比分析",
                "{company_name} {metric} 详细财务数据"
            ],
            'business_info': [
                "{company_name} 的 {aspect} 相关信息",
                "{company_name} {aspect} 详细介绍",
                "{company_name} {aspect} 具体情况",
                "{company_name} 的 {aspect} 和核心竞争力",
                "关于 {company_name} {aspect} 的分析",
                "{company_name} {aspect} 最新动态",
                "{company_name} 在 {aspect} 方面的优势",
                "{company_name} {aspect} 商业模式分析"
            ],
            'general': [
                "关于 {topic} 的详细信息包括",
                "以下是关于 {topic} 的重要信息",
                "{topic} 的相关内容主要有",
                "{topic} 详细解释和分析",
                "{topic} 的核心要点总结",
                "{topic} 全面介绍",
                "深入解析 {topic}",
                "{topic} 相关知识点汇总"
            ]
        }
        
    @timeout(seconds=8, default=[])
    def generate_hypothetical_answers(self, query: str, num_answers: int = 1) -> List[str]:
        """
        为给定查询生成假设答案（超轻量级版本，优先使用模板，必要时才调用LLM）
        
        Args:
            query: 用户查询
            num_answers: 要生成的假设答案数量
            
        Returns:
            假设答案列表
        """
        if not query or num_answers <= 0:
            return []
        
        start_time = time.time()
        logger.info(f"为查询生成 {num_answers} 个检索增强表达式: {query[:100]}...")
        
        hypothetical_answers = []
        
        # 1. 首先尝试使用模板生成增强表达式（无需LLM调用）
        template_answers = self._generate_from_templates(query, max(num_answers, 1))
        if template_answers:
            hypothetical_answers.extend(template_answers[:num_answers])
            logger.info(f"从模板生成了 {len(hypothetical_answers)} 个增强表达式")
        
        # 2. 如果模板生成的答案不足且有LLM可用，使用LLM补充
        remaining = num_answers - len(hypothetical_answers)
        if remaining > 0 and self.llm:
            try:
                llm_answers = self._generate_with_llm(query, remaining)
                hypothetical_answers.extend(llm_answers)
                logger.info(f"从LLM生成了 {len(llm_answers)} 个增强表达式")
            except Exception as e:
                logger.warning(f"使用LLM生成增强表达式失败: {e}")
        
        # 3. 如果仍然没有生成足够的答案，使用简单的查询变换
        remaining = num_answers - len(hypothetical_answers)
        if remaining > 0:
            fallback_answers = self._generate_fallback_expressions(query, remaining)
            hypothetical_answers.extend(fallback_answers)
            logger.info(f"生成了 {len(fallback_answers)} 个备用增强表达式")
        
        # 去重并限制数量
        hypothetical_answers = list(dict.fromkeys(hypothetical_answers))[:num_answers]
        
        logger.info(f"成功生成 {len(hypothetical_answers)} 个检索增强表达式，耗时: {time.time() - start_time:.2f}秒")
        return hypothetical_answers
    
    def _generate_from_templates(self, query: str, num_answers: int) -> List[str]:
        """增强版模板生成，支持业务信息类型，并优化对查询信息的利用"""
        results = []
        
        # 提取查询中的关键信息
        extracted_info = self._extract_query_info(query)
        query_type = extracted_info.get('type', 'general')
        
        # 根据查询类型选择模板
        if query_type in self.query_templates:
            templates = self.query_templates[query_type]
            
            # 生成多个变体
            for i in range(num_answers):
                template = templates[i % len(templates)]
                
                try:
                    # 填充模板
                    if query_type == 'company_background':
                        # 优化公司背景查询的模板填充
                        company_name = extracted_info.get('company_name', '')
                        aspect = extracted_info.get('aspect', '')
                        
                        # 如果缺少公司名称，使用从查询中提取的关键词补充
                        if not company_name and extracted_info.get('keywords'):
                            company_name = ''.join(extracted_info.get('keywords', [])[:2])
                        
                        result = template.format(
                            company_name=company_name,
                            aspect=aspect
                        )
                    elif query_type == 'financial_data':
                        # 优化财务数据查询的模板填充
                        company_name = extracted_info.get('company_name', '')
                        year = extracted_info.get('year', '')
                        metric = extracted_info.get('metric', '')
                        
                        # 如果缺少某些信息，使用通用表述
                        if not year:
                            year = '最近年度'
                        if not company_name and extracted_info.get('keywords'):
                            company_name = ''.join(extracted_info.get('keywords', [])[:2])
                        
                        result = template.format(
                            company_name=company_name,
                            year=year,
                            metric=metric
                        )
                    elif query_type == 'business_info':
                        # 新增业务信息类型的模板填充
                        company_name = extracted_info.get('company_name', '')
                        aspect = extracted_info.get('aspect', '')
                        
                        if not company_name and extracted_info.get('keywords'):
                            company_name = ''.join(extracted_info.get('keywords', [])[:2])
                        
                        result = template.format(
                            company_name=company_name,
                            aspect=aspect
                        )
                    else:
                        # 通用查询模板填充
                        topic = extracted_info.get('topic', query)
                        
                        # 如果有关键词，加入关键词增强
                        if extracted_info.get('keywords'):
                            keywords_str = ' '.join(extracted_info.get('keywords', []))
                            result = f"{template.format(topic=topic)} {keywords_str}"
                        else:
                            result = template.format(topic=topic)
                    
                    # 清理可能的多余空格和重复内容
                    result = ' '.join(result.split())
                    
                    # 确保生成的表达式不为空且有意义
                    if result and not self._is_invalid_answer(result):
                        results.append(result)
                except KeyError as e:
                    logger.warning(f"模板填充失败，缺少键: {e}")
                    # 如果缺少必要的信息，尝试使用备选模板或跳过
                    continue
        
        # 如果生成的结果不足，尝试使用通用模板补充
        if len(results) < num_answers and 'general' in self.query_templates:
            general_templates = self.query_templates['general']
            remaining = num_answers - len(results)
            
            for i in range(remaining):
                template = general_templates[i % len(general_templates)]
                try:
                    result = template.format(topic=query)
                    if result and not self._is_invalid_answer(result):
                        results.append(result)
                except Exception:
                    continue
        
        # 去重并限制数量
        results = list(dict.fromkeys(results))[:num_answers]
        
        return results
    
    def _generate_with_llm(self, query: str, num_answers: int) -> List[str]:
        """使用LLM生成增强表达式（仅在必要时使用）"""
        results = []
        
        # 构建更简洁的提示词，专注于生成检索增强表达式
        prompt = f"""你需要为以下查询生成检索增强表达式，使其更适合向量检索。请保持简洁，突出关键概念。

原始查询: {query}

增强表达式（只需输出表达式本身，不要添加其他说明）:"""
        
        for i in range(num_answers):
            try:
                # 使用更低的温度和更短的token限制，加快生成速度
                response = self.llm.invoke(
                    prompt,
                    temperature=0.5,
                    max_tokens=100,
                    timeout=5  # 设置LLM调用超时
                )
                
                # 提取生成的内容
                if hasattr(response, 'content'):
                    answer = response.content.strip()
                else:
                    answer = str(response).strip()
                
                if answer and not self._is_invalid_answer(answer):
                    results.append(answer)
            except Exception as e:
                logger.error(f"LLM生成第 {i+1} 个增强表达式时出错: {e}")
                break  # 出错时停止尝试
        
        return results
    
    def _generate_fallback_expressions(self, query: str, num_answers: int) -> List[str]:
        """生成备用增强表达式（无需外部依赖）"""
        results = []
        
        # 简单的查询变换策略
        transformations = [
            lambda q: f"{q} 详细信息",
            lambda q: f"关于 {q} 的重要内容",
            lambda q: f"{q} 主要情况",
            lambda q: f"{q} 关键数据"
        ]
        
        for i in range(num_answers):
            transform = transformations[i % len(transformations)]
            result = transform(query)
            results.append(result)
        
        return results
    
    def _extract_query_info(self, query: str) -> Dict[str, str]:
        """从查询中提取关键信息，增强对不同类型查询的识别"""
        info = {'type': 'general', 'keywords': []}
        
        # 提取年份信息
        year_match = re.search(r'20\d{2}|19\d{2}', query)
        if year_match:
            info['year'] = year_match.group()
        
        # 提取财务数据类型关键词 - 扩展更多财务指标
        financial_metrics = [
            '毛利率', '收入', '占比', '净利润', '收益率', '市盈率', '市净率',
            '营业收入', '净利润率', '总资产', '负债', '资产负债率', '现金流', 
            '研发投入', '营收', '成本', '费用', '税费', '每股收益', 'ROE', 'ROA',
            '市场份额', '市值', '估值', '股价', '分红', '增长率', '投资回报'
        ]
        for metric in financial_metrics:
            if metric in query:
                info['metric'] = metric
                info['type'] = 'financial_data'
                break
        
        # 如果尚未识别为财务数据，检查公司背景相关查询
        if info['type'] == 'general':
            company_aspects = [
                '股权结构', '代持', '股东', '持股', '控股股东', '历史沿革',
                '成立时间', '注册资本', '发起人', '注册地址', '法定代表人',
                '组织结构', '公司架构', '管理团队', '董监高', '高管信息',
                '子公司', '分公司', '关联方', '实际控制人', '控股比例'
            ]
            for aspect in company_aspects:
                if aspect in query:
                    info['aspect'] = aspect
                    info['type'] = 'company_background'
                    # 提取公司名称
                    company_name = self._extract_company_name(query)
                    if company_name:
                        info['company_name'] = company_name
                    break
        
        # 如果尚未识别为特定类型，检查业务相关查询
        if info['type'] == 'general':
            business_aspects = [
                '主营业务', '产品', '服务', '业务范围', '核心业务',
                '商业模式', '经营模式', '盈利模式', '客户', '供应商',
                '市场定位', '竞争优势', '行业地位', '发展战略', '未来规划'
            ]
            for aspect in business_aspects:
                if aspect in query:
                    info['aspect'] = aspect
                    info['type'] = 'business_info'
                    # 提取公司名称
                    company_name = self._extract_company_name(query)
                    if company_name:
                        info['company_name'] = company_name
                    break
        
        # 提取关键词（使用jieba分词提高准确性）
        try:
            keywords = jieba.lcut(query)
            # 过滤掉停用词和短词
            stop_words = {'的', '了', '在', '是', '我', '有', '和', '就', '不', '人', '都', '一', '一个', '上', '也', '很', '到', '说', '要', '去', '你', '会', '着', '没有', '看', '好', '自己', '这'}
            filtered_keywords = [kw for kw in keywords if kw not in stop_words and len(kw) > 1]
            info['keywords'] = filtered_keywords[:5]  # 最多保留5个关键词
        except Exception as e:
            logger.warning(f"分词提取关键词失败: {e}")
        
        # 如果没有识别出特定类型，使用通用主题
        if info['type'] == 'general':
            info['topic'] = query
        
        return info
    
    def _extract_company_name(self, query: str) -> Optional[str]:
        """增强版公司名称提取，支持更多公司名称格式和缩写"""
        if not query:
            return None
        
        # 常见的公司后缀列表，按长度排序以优先匹配更具体的后缀
        company_suffixes = [
            '股份有限公司', '有限责任公司', '有限公司', '集团有限公司',
            '集团股份有限公司', '科技股份有限公司', '技术股份有限公司',
            '集团', '公司', '科技', '技术', '控股', '产业', '发展'
        ]
        
        # 首先尝试提取完整的公司名称（含后缀）
        for suffix in company_suffixes:
            # 构建匹配模式：中文+后缀，确保前后不是字母数字
            pattern = rf'(?<![a-zA-Z0-9])[\u4e00-\u9fa5]{{2,}}{re.escape(suffix)}(?![a-zA-Z0-9])'
            match = re.search(pattern, query)
            if match:
                return match.group()
        
        # 尝试提取不带后缀的知名公司简称或专有名词
        famous_company_patterns = [
            r'(?<![a-zA-Z0-9])[\u4e00-\u9fa5]{{2,}}(?:银行|证券|保险|基金)(?![a-zA-Z0-9])',
            r'(?<![a-zA-Z0-9])[\u4e00-\u9fa5]{{2,}}(?:科技|数码|网络)(?![a-zA-Z0-9])',
            r'(?<![a-zA-Z0-9])[\u4e00-\u9fa5]{{3,}}(?:集团|控股)(?![a-zA-Z0-9])'
        ]
        
        for pattern in famous_company_patterns:
            match = re.search(pattern, query)
            if match:
                return match.group()
        
        # 尝试提取可能的公司名称（2-4个连续中文字符）
        general_company_pattern = r'(?<![a-zA-Z0-9])[\u4e00-\u9fa5]{{2,4}}(?!([\u4e00-\u9fa5]{1,2}的|是|在|了|和|等))'
        matches = re.finditer(general_company_pattern, query)
        
        # 优先选择靠近查询开头或财务指标附近的匹配
        for match in matches:
            company_candidate = match.group()
            # 检查候选名称是否在查询的前半部分或靠近财务指标关键词
            if (match.start() < len(query) / 2 or 
                any(keyword in query[max(0, match.start()-20):match.end()+20] 
                    for keyword in ['公司', '企业', '集团', '财务', '年报'])):
                return company_candidate
        
        return None
    
    def _is_invalid_answer(self, answer: str) -> bool:
        """
        检查答案是否无效
        """
        # 检查是否为空
        if not answer:
            return True
        
        # 检查是否过于简短
        if len(answer) < 10:
            return True
        
        return False

class LightweightHyDEEnhancer:
    """
    轻量级HyDE增强器，减少资源消耗，提高性能
    """
    
    def __init__(self, hyde_generator: LightweightHyDEGenerator):
        """
        初始化轻量级HyDE增强器
        
        Args:
            hyde_generator: 轻量级HyDE生成器实例
        """
        self.hyde_generator = hyde_generator
    
    @timeout(seconds=15, default=[])
    def enhance_query(self, original_query: str, vector_store, company_name: str = None, k: int = 4) -> List[Any]:
        """
        增强版HyDE查询增强，利用优化后的功能提升检索质量和性能
        
        Args:
            original_query: 原始用户查询
            vector_store: 向量存储实例
            company_name: 公司名称（可选）
            k: 要返回的结果数量
            
        Returns:
            增强检索的文档列表
        """
        start_time = time.time()
        logger.info(f"使用增强版HyDE增强查询: {original_query[:100]}...")
        
        # 如果没有提供公司名称，尝试从查询中提取
        if not company_name:
            extracted_company = self.hyde_generator._extract_company_name(original_query)
            if extracted_company:
                company_name = extracted_company
                logger.info(f"从查询中提取公司名称: {company_name}")
        
        # 提取查询信息用于策略选择
        query_info = self.hyde_generator._extract_query_info(original_query)
        query_type = query_info.get('type', 'general')
        
        # 根据查询类型调整检索参数
        retrieval_params = {
            'k': k,
            'use_company_search': bool(company_name)
        }
        
        # 对于财务数据和公司背景查询，增加返回文档数量以提高召回率
        if query_type in ['financial_data', 'company_background']:
            retrieval_params['k'] = min(k * 2, 8)
        
        # 生成检索增强表达式（利用优化后的生成器）
        num_expressions = 3 if query_type in ['financial_data', 'company_background'] else 2
        enhanced_expressions = self.hyde_generator.generate_hypothetical_answers(original_query, num_answers=num_expressions)
        
        # 如果没有生成有效的增强表达式，回退到原始查询
        if not enhanced_expressions:
            logger.warning("未能生成有效的检索增强表达式，使用原始查询进行检索")
            if retrieval_params['use_company_search']:
                return vector_store.company_specific_search(company_name, original_query, k=retrieval_params['k'])
            else:
                return vector_store.similarity_search(original_query, k=retrieval_params['k'])
        
        # 策略1: 首先尝试使用关键词增强（优化版）
        try:
            # 提取优化后的关键词
            query_keywords = self._extract_keywords(original_query, max_keywords=5)
            if query_keywords:
                # 构建基于关键词的增强查询，根据查询类型调整权重
                if query_type == 'financial_data' and query_info.get('metric'):
                    # 财务查询：突出财务指标
                    keyword_enhanced_query = f"{original_query} {query_info.get('metric', '')} {query_info.get('year', '')} {' '.join(query_keywords)}"
                elif query_type == 'company_background' and query_info.get('aspect'):
                    # 公司背景查询：突出查询方面
                    keyword_enhanced_query = f"{original_query} {query_info.get('aspect', '')} {' '.join(query_keywords)}"
                else:
                    # 通用查询：混合关键词
                    keyword_enhanced_query = original_query + " " + " ".join(query_keywords)
                
                logger.info(f"使用优化的关键词增强查询，类型: {query_type}")
                if retrieval_params['use_company_search']:
                    docs = vector_store.company_specific_search(company_name, keyword_enhanced_query, k=retrieval_params['k'])
                else:
                    docs = vector_store.similarity_search(keyword_enhanced_query, k=retrieval_params['k'])
                
                # 如果检索到足够的结果，进行排序后返回
                if docs and len(docs) >= k:
                    sorted_docs = self._simple_sort_docs(docs, original_query, company_name)
                    final_docs = sorted_docs[:k]
                    logger.info(f"关键词增强检索成功，返回 {len(final_docs)} 个结果，耗时: {time.time() - start_time:.2f}秒")
                    return final_docs
        except Exception as e:
            logger.warning(f"关键词增强检索出错: {e}")
        
        # 策略2: 使用生成的增强表达式进行检索（优化版）
        try:
            # 合并原始查询和增强表达式，更智能地构建组合查询
            combined_queries = []
            
            # 1. 原始查询 + 所有增强表达式
            full_combined = original_query
            for expr in enhanced_expressions:
                full_combined += " " + expr
                # 限制总长度，但允许更长的查询以包含更多信息
                if len(full_combined) > 500:
                    full_combined = full_combined[:500]
                    break
            combined_queries.append(full_combined)
            
            # 2. 仅使用增强表达式（对于复杂查询可能更有效）
            for expr in enhanced_expressions[:2]:  # 最多使用前两个增强表达式
                combined_queries.append(expr)
            
            # 依次尝试不同的组合查询
            for combined_query in combined_queries:
                logger.info(f"使用增强表达式组合进行检索")
                if retrieval_params['use_company_search']:
                    docs = vector_store.company_specific_search(company_name, combined_query, k=min(retrieval_params['k'] * 2, 10))
                else:
                    docs = vector_store.similarity_search(combined_query, k=min(retrieval_params['k'] * 2, 10))
                
                # 如果检索到结果，进行智能排序后返回
                if docs:
                    # 使用优化后的排序函数
                    sorted_docs = self._simple_sort_docs(docs, original_query, company_name)
                    final_docs = sorted_docs[:k]
                    logger.info(f"增强表达式检索成功，返回 {len(final_docs)} 个结果，耗时: {time.time() - start_time:.2f}秒")
                    return final_docs
        except Exception as e:
            logger.warning(f"增强表达式检索出错: {e}")
        
        # 最终回退到原始查询（优化版）
        logger.warning("所有增强策略失败，回退到原始查询")
        if retrieval_params['use_company_search']:
            docs = vector_store.company_specific_search(company_name, original_query, k=retrieval_params['k'])
        else:
            docs = vector_store.similarity_search(original_query, k=retrieval_params['k'])
        
        # 即使回退，也对结果进行排序以提高质量
        if docs:
            docs = self._simple_sort_docs(docs, original_query, company_name)[:k]
        
        logger.info(f"HyDE增强检索完成，返回 {len(docs)} 个结果，耗时: {time.time() - start_time:.2f}秒")
        return docs
    
    def _simple_sort_docs(self, docs: List[Any], original_query: str, company_name: str = None) -> List[Any]:
        """
        增强版文档排序函数，支持更多评分维度和类型识别
        """
        if not docs:
            return []
        
        # 提取原始查询的核心关键词（增加关键词数量以提高匹配准确性）
        query_keywords = self._extract_keywords(original_query, max_keywords=5)
        
        # 提取查询信息用于类型识别
        query_info = self.hyde_generator._extract_query_info(original_query)
        query_type = query_info.get('type', 'general')
        financial_metric = query_info.get('metric', '')
        
        scored_docs = []
        for doc in docs:
            score = 0
            content = getattr(doc, 'page_content', str(doc)).lower()
            
            # 1. 公司名称匹配加分（增强版本，支持更多匹配情况）
            if company_name:
                company_lower = company_name.lower()
                # 完整匹配加分
                if company_lower in content:
                    score += 2.0
                # 部分匹配（如果公司名称较长）
                elif len(company_lower) > 4:
                    # 检查公司名称的主要部分是否匹配
                    main_parts = re.findall(r'[\u4e00-\u9fa5]{2,}', company_lower)
                    for part in main_parts:
                        if part in content:
                            score += 0.8
                            break
            
            # 2. 关键词匹配加分（改进版，支持多个关键词匹配）
            matched_keywords = 0
            for keyword in query_keywords:
                if keyword.lower() in content:
                    score += 0.8  # 提高关键词匹配的权重
                    matched_keywords += 1
            
            # 3. 文档长度评分（更加精细的长度评估）
            content_length = len(content)
            if 200 <= content_length <= 2000:
                score += 0.5  # 适中长度的文档通常质量较好
            elif content_length > 2000:
                score += 0.3  # 较长文档但可能包含冗余信息
            elif content_length < 100:
                score -= 0.3  # 太短的文档可能质量不高
            
            # 4. 基于查询类型的特定评分
            if query_type == 'financial_data' and financial_metric:
                # 财务数据查询特别评分
                if financial_metric.lower() in content:
                    score += 1.2  # 提高财务指标匹配的权重
                # 检查是否包含数字和单位
                if any(unit in content for unit in ['元', '万元', '亿元', '%', '倍']):
                    if re.search(r'\d+(\.\d+)?', content):
                        score += 0.5  # 包含数字和单位的文档可能更相关
            
            elif query_type == 'company_background':
                # 公司背景查询特别评分
                relevant_terms = ['成立', '注册', '资本', '股东', '股权', '历史', '沿革', '发起人']
                for term in relevant_terms:
                    if term in content:
                        score += 0.3
                        break
            
            elif query_type == 'business_info':
                # 业务信息查询特别评分
                relevant_terms = ['业务', '产品', '服务', '客户', '市场', '模式', '优势']
                for term in relevant_terms:
                    if term in content:
                        score += 0.3
                        break
            
            # 5. 检查是否包含年份信息（如果查询中包含年份）
            if query_info.get('year'):
                if query_info['year'] in content:
                    score += 0.5
            
            # 6. 检查文档元数据（如果有）
            if hasattr(doc, 'metadata'):
                metadata = doc.metadata
                # 来源质量评分
                if isinstance(metadata, dict):
                    # 检查是否有来源信息并评分
                    if 'source' in metadata or 'file_name' in metadata:
                        score += 0.2
                    # 检查是否有页码或章节信息
                    if any(key in metadata for key in ['page', 'section', 'chapter']):
                        score += 0.1
            
            scored_docs.append((doc, score))
        
        # 按分数排序，降序
        scored_docs.sort(key=lambda x: x[1], reverse=True)
        
        # 返回排序后的文档列表（去掉分数）
        return [doc for doc, score in scored_docs]
    
    def _extract_keywords(self, text: str, max_keywords: int = 5) -> List[str]:
        """
        简化的关键词提取函数，减少计算量
        """
        # 移除常见的停用词
        stop_words = ['的', '了', '在', '是', '我', '有', '和', '就', '不', '人', '都', '一', '一个', '上', '也', '很', '到', '说', '要', '去', '你', '会', '着', '没有', '看', '好', '自己', '这']
        
        # 提取关键词（过滤掉停用词和标点符号）
        keywords = []
        words = re.findall(r'[\u4e00-\u9fa5a-zA-Z]+', text)  # 提取中文字符和英文字母
        
        for word in words:
            if word not in stop_words and len(word) > 1:
                keywords.append(word)
                if len(keywords) >= max_keywords:
                    break  # 达到最大关键词数量后停止
        
        return keywords

# 工厂函数，用于创建轻量级HyDE组件
def create_hyde_enhancer():
    """
    创建轻量级HyDE增强器实例（高度优化版）
    """
    start_time = time.time()
    try:
        # 尝试获取LLM实例（可选）
        llm = None
        try:
            from app.agent.llm import get_llm
            llm = get_llm()
            logger.info("成功获取LLM实例")
        except Exception as llm_err:
            logger.warning(f"无法获取LLM实例，将使用模板和关键词增强: {llm_err}")
        
        # 创建轻量级HyDE生成器
        hyde_generator = LightweightHyDEGenerator(llm)
        # 创建轻量级HyDE增强器
        hyde_enhancer = LightweightHyDEEnhancer(hyde_generator)
        
        logger.info(f"轻量级HyDE增强器创建成功，耗时: {time.time() - start_time:.2f}秒")
        return hyde_enhancer
    except Exception as e:
        logger.error(f"创建HyDE增强器失败: {e}")
        import traceback
        logger.debug(f"创建HyDE增强器失败的详细堆栈: {traceback.format_exc()}")
        return None

# 兼容性导入，确保现有代码可以正常工作
HyDEGenerator = LightweightHyDEGenerator
HyDEEnhancer = LightweightHyDEEnhancer