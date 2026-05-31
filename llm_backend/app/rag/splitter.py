# 使用较新的langchain_text_splitters模块
import re
from typing import List, Dict, Optional
from langchain_text_splitters import RecursiveCharacterTextSplitter, TokenTextSplitter
from langchain_core.documents import Document
from ..core.config import settings
from ..core.logger import logger


# ====== 层级感知切分器 ======

# 招股书标题层级正则模式: (级别, 编译正则)
# 支持带 # 前缀（如 "# 第五章 xxx"）和纯文本（如 "第五章 xxx"）两种格式
HEADING_PATTERNS = [
    (1, re.compile(r'^#*\s*第[一二三四五六七八九十百千]+章\s+.+', re.MULTILINE)),
    (2, re.compile(r'^#*\s*第[一二三四五六七八九十百千]+节\s+.+', re.MULTILINE)),
    (3, re.compile(r'^#*\s*[一二三四五六七八九十百千]+[、.]\s*.+', re.MULTILINE)),
    (4, re.compile(r'^#*\s*(?<!\d)\d{1,2}[、.]\s+\S.{4,}', re.MULTILINE)),  # 仅整数编号，不匹配小数
    (5, re.compile(r'^#*\s*\d+\.\d+\s+.+', re.MULTILINE)),
]

# 招股书常见章节名称关键词映射（用于查询时自动提取过滤条件）
CHAPTER_KEYWORD_MAP = {
    '风险因素': ['风险', '不确定', '风险因素', '风险提示'],
    '发行人基本情况': ['基本情况', '发行人', '公司概况', '历史沿革', '发行人基本情况'],
    '业务和技术': ['业务', '技术', '主营业务', '产品', '服务', '行业地位', '市场地位'],
    '同业竞争': ['同业竞争', '关联交易', '关联方'],
    '董事': ['董事', '监事', '高级管理人员', '管理层', '高管'],
    '公司治理': ['公司治理', '治理结构', '内部控制'],
    '财务会计': ['财务', '会计', '资产', '负债', '收入', '利润', '现金流', '营业收入', '净利润', '毛利率'],
    '管理层讨论': ['管理层讨论', '经营分析', '经营情况', '财务分析'],
    '募集资金': ['募集资金', '资金运用', '投资项目'],
    '股本': ['股本', '股权', '股东', '持股', '股份'],
    '发行': ['发行', '上市', '申购', '承销'],
}

# 反向映射：关键词 → 章节名称列表
KEYWORD_TO_CHAPTER: Dict[str, List[str]] = {}
for _chapter_name, _keywords in CHAPTER_KEYWORD_MAP.items():
    for _kw in _keywords:
        if _kw not in KEYWORD_TO_CHAPTER:
            KEYWORD_TO_CHAPTER[_kw] = []
        KEYWORD_TO_CHAPTER[_kw].append(_chapter_name)


class HierarchyAwareSplitter:
    """层级感知文档切分器，专为招股书等结构化金融文档设计
    
    核心思路：
    1. 先按标题（章/节/款）拆分文本，保持语义完整性
    2. 每个 chunk 携带完整层级路径元数据（chapter/section/chapter_path）
    3. 超长章节进行二次字符切分，避免语义断裂
    4. 可选：在 chunk 内容前添加章节路径，提升嵌入质量
    """
    
    def __init__(
        self,
        chunk_size: int = 1200,
        chunk_overlap: int = 200,
        min_chunk_size: int = 80,
        prepend_chapter_path: bool = True,
    ):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.min_chunk_size = min_chunk_size
        self.prepend_chapter_path = prepend_chapter_path
        self._fallback_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", "。", "；", "，", " ", ""],
        )
    
    def split_documents(self, documents: List[Document]) -> List[Document]:
        """切分文档列表，保留层级信息"""
        all_chunks = []
        for doc in documents:
            chunks = self._split_single_document(doc)
            all_chunks.extend(chunks)
        logger.info(f"层级感知切分完成: {len(documents)} 个文档 → {len(all_chunks)} 个文本块")
        return all_chunks
    
    def _split_single_document(self, doc: Document) -> List[Document]:
        """对单个文档进行层级感知切分"""
        text = doc.page_content
        base_metadata = doc.metadata.copy()
        
        # 1. 按标题层级拆分
        sections = self._split_by_headings(text)
        
        # 2. 对每个 section 创建 Document，超长的二次切分
        chunks = []
        for section in sections:
            section_text = section['text']
            hierarchy = section['hierarchy']
            
            # 构建元数据
            section_metadata = base_metadata.copy()
            section_metadata.update({
                'chapter': hierarchy.get('chapter', ''),
                'section': hierarchy.get('section', ''),
                'subsection': hierarchy.get('subsection', ''),
                'heading': section.get('heading', ''),
                'chapter_path': self._build_chapter_path(hierarchy),
            })
            
            # 可选：在内容前添加章节路径，提升嵌入质量
            if self.prepend_chapter_path and section_metadata['chapter_path']:
                content_with_path = f"[{section_metadata['chapter_path']}]\n{section_text}"
            else:
                content_with_path = section_text
            
            # 超长章节二次切分
            if len(content_with_path) > self.chunk_size:
                sub_chunks = self._fallback_splitter.split_text(content_with_path)
                for j, sub_text in enumerate(sub_chunks):
                    chunk_metadata = section_metadata.copy()
                    chunk_metadata['chunk_index'] = j
                    chunk_metadata['total_chunks'] = len(sub_chunks)
                    chunks.append(Document(page_content=sub_text, metadata=chunk_metadata))
            else:
                section_metadata['chunk_index'] = 0
                section_metadata['total_chunks'] = 1
                chunks.append(Document(page_content=content_with_path, metadata=section_metadata))
        
        # 没有识别到标题 → 回退到常规切分
        if not chunks:
            sub_chunks = self._fallback_splitter.split_text(text)
            for j, sub_text in enumerate(sub_chunks):
                chunk_metadata = base_metadata.copy()
                chunk_metadata['chunk_index'] = j
                chunk_metadata['total_chunks'] = len(sub_chunks)
                chunks.append(Document(page_content=sub_text, metadata=chunk_metadata))
        
        return chunks
    
    def _split_by_headings(self, text: str) -> List[Dict]:
        """按标题层级拆分文本，返回 section 列表"""
        lines = text.split('\n')
        sections = []
        current_lines = []
        current_hierarchy = {}
        current_heading = ''
        
        for line in lines:
            stripped = line.strip()
            matched = False
            
            for level, pattern in HEADING_PATTERNS:
                match = pattern.match(stripped)
                if match:
                    # 保存前一个 section
                    if current_lines:
                        section_text = '\n'.join(current_lines).strip()
                        if len(section_text) >= self.min_chunk_size:
                            sections.append({
                                'text': section_text,
                                'heading': current_heading,
                                'hierarchy': current_hierarchy.copy(),
                            })
                    
                    # 更新层级（遇到上级标题时清除下级残留）
                    heading_text = re.sub(r'^#+\s*', '', stripped)
                    if level == 1:
                        current_hierarchy = {'chapter': heading_text}
                    elif level == 2:
                        # 新的「节」出现，清除更下级的 subsection
                        current_hierarchy = {k: v for k, v in current_hierarchy.items() if k == 'chapter'}
                        current_hierarchy['section'] = heading_text
                    elif level == 3:
                        current_hierarchy['subsection'] = heading_text
                    else:
                        current_hierarchy[f'level_{level}'] = heading_text
                    
                    current_heading = heading_text
                    current_lines = [line]
                    matched = True
                    break
            
            if not matched:
                current_lines.append(line)
        
        # 保存最后一个 section
        if current_lines:
            section_text = '\n'.join(current_lines).strip()
            if len(section_text) >= self.min_chunk_size:
                sections.append({
                    'text': section_text,
                    'heading': current_heading,
                    'hierarchy': current_hierarchy.copy(),
                })
        
        if not sections:
            sections = [{'text': text, 'heading': '', 'hierarchy': {}}]
        
        return sections
    
    def _build_chapter_path(self, hierarchy: Dict) -> str:
        """构建章节路径，如 '第一章 风险因素 > 第一节 行业风险'"""
        parts = []
        for key in ['chapter', 'section', 'subsection']:
            if key in hierarchy and hierarchy[key]:
                parts.append(hierarchy[key])
        return ' > '.join(parts)


# ====== 按章切分器（仅按"第X章"切分，保持章节完整性）======

class ChapterLevelSplitter:
    """按章（第X章）切分器，每个章节作为一个独立 chunk，保持语义完整性
    
    与 HierarchyAwareSplitter 的区别：
    - HierarchyAwareSplitter 按所有层级（章/节/款）切分，每节一个 chunk
    - ChapterLevelSplitter 只识别「第X章」，整章内容合并为一个 chunk
    
    适用场景：
    - 需要按章节检索完整上下文
    - RAG 中按章节过滤和召回
    """
    
    def __init__(
        self,
        max_chapter_chars: int = 8000,
        min_chapter_chars: int = 100,
        chapter_overlap: int = 200,
        prepend_chapter_title: bool = True,
        skip_toc: bool = True,
    ):
        """
        Args:
            max_chapter_chars: 章节最大字符数，超过则二次切分
            min_chapter_chars: 最小章节字符数，低于此值的片段丢弃
            chapter_overlap: 二次切分时的重叠量
            prepend_chapter_title: 是否在 chunk 前添加章节标题
            skip_toc: 是否跳过目录部分（正文前的目录/摘要）
        """
        self.max_chapter_chars = max_chapter_chars
        self.min_chapter_chars = min_chapter_chars
        self.chapter_overlap = chapter_overlap
        self.prepend_chapter_title = prepend_chapter_title
        self.skip_toc = skip_toc
        
        # 章标题正则：匹配 "第X章  标题" 或 "第X章：标题" 等
        self.chapter_pattern = HEADING_PATTERNS[0][1]  # level 1
        
        # 二次切分器（用于超长章节）
        self._fallback_splitter = RecursiveCharacterTextSplitter(
            chunk_size=max_chapter_chars,
            chunk_overlap=chapter_overlap,
            separators=["\n\n", "\n", "。", "；", "，", " ", ""],
        )
    
    def split_documents(self, documents: List[Document]) -> List[Document]:
        """按章切分文档列表"""
        all_chunks = []
        for doc in documents:
            chunks = self._split_single_document(doc)
            all_chunks.extend(chunks)
        logger.info(
            f"按章切分完成: {len(documents)} 个文档 → {len(all_chunks)} 个章节块"
        )
        return all_chunks
    
    def _split_single_document(self, doc: Document) -> List[Document]:
        """对单个文档按章切分"""
        text = doc.page_content
        base_metadata = doc.metadata.copy()

        chapters = self._split_by_chapters(text)

        chunks = []
        for chapter in chapters:
            chapter_title = chapter['title']
            chapter_text = chapter['text']

            if len(chapter_text.strip()) < self.min_chapter_chars:
                continue

            chapter_metadata = base_metadata.copy()
            chapter_metadata.update({
                'chapter': chapter_title,
                'chapter_index': chapter['index'],
                'total_chapters': chapter['total'],
                'chapter_path': chapter_title,
            })

            # 可选：在内容前添加章节标题，提升嵌入质量
            # chapter_text 已包含标题行（_split_by_chapters 保留了标题），避免重复添加
            title_in_content = bool(re.match(r'^#*\s*' + re.escape(chapter_title), chapter_text.strip())) if chapter_title else False
            if self.prepend_chapter_title and chapter_title and not title_in_content:
                content_with_title = f"# {chapter_title}\n\n{chapter_text}"
            else:
                content_with_title = chapter_text

            # 超长章节二次切分
            if len(content_with_title) > self.max_chapter_chars:
                sub_texts = self._fallback_splitter.split_text(content_with_title)
                for j, sub_text in enumerate(sub_texts):
                    sub_meta = chapter_metadata.copy()
                    sub_meta['sub_chunk_index'] = j
                    sub_meta['sub_chunk_total'] = len(sub_texts)
                    chunks.append(Document(page_content=sub_text, metadata=sub_meta))
            else:
                chunks.append(Document(page_content=content_with_title, metadata=chapter_metadata))

        return chunks
    
    def _split_by_chapters(self, text: str) -> List[Dict]:
        """
        仅按章标题（第X章）拆分文本，忽略节/款等子标题

        Returns:
            [{title: '第一章 释义', text: '...', index: 1, total: 19}, ...]
        """
        lines = text.split('\n')
        chapters = []
        current_title = ''  # 无标题=前导内容（目录/扉页等）
        current_lines = []
        chapter_index = 0

        for line in lines:
            stripped = line.strip()

            # 检查是否为章标题（level 1 pattern）
            if self.chapter_pattern.match(stripped):
                # 保存前一个章节
                if current_lines:
                    chapter_text = '\n'.join(current_lines).strip()
                    chapters.append({
                        'title': current_title,
                        'text': chapter_text,
                    })

                chapter_index += 1
                current_title = re.sub(r'^#+\s*', '', stripped)
                current_lines = [stripped]  # 保留章节标题本身在内容中
            else:
                current_lines.append(line)

        # 保存最后一个章节
        if current_lines:
            chapter_text = '\n'.join(current_lines).strip()
            chapters.append({
                'title': current_title,
                'text': chapter_text,
            })

        # 跳过目录/前言部分（无章标题的前导内容）
        if self.skip_toc:
            chapters = [c for c in chapters if c['title']]

        # 补全 index 和 total
        total = len(chapters)
        for i, c in enumerate(chapters):
            c['index'] = i + 1
            c['total'] = total

        logger.info(f"按章拆分完成: 共识别 {total} 章")
        return chapters


def split_by_chapters(documents: List[Document], max_chapter_chars: int = 8000) -> List[Document]:
    """便捷函数：按章切分文档
    
    Args:
        documents: 文档列表
        max_chapter_chars: 章节最大字符数
        
    Returns:
        按章切分的 Document 列表
    """
    splitter = ChapterLevelSplitter(
        max_chapter_chars=max_chapter_chars,
        prepend_chapter_title=True,
        skip_toc=True,
    )
    return splitter.split_documents(documents)


def extract_chapter_filter(query: str) -> Optional[Dict]:
    """
    从用户查询中提取章节过滤条件
    
    根据查询中的关键词，匹配招股书常见章节名称，
    返回可用于元数据过滤的条件字典。
    
    Args:
        query: 用户查询字符串
        
    Returns:
        元数据过滤条件字典，或 None
        
    Examples:
        >>> extract_chapter_filter("北京银行的风险因素有哪些")
        {'chapter_path': {'$regex': '风险因素'}}
        >>> extract_chapter_filter("公司的业务模式是什么")
        {'chapter_path': {'$regex': '业务和技术'}}
    """
    matched_chapters = set()
    
    for keyword, chapter_names in KEYWORD_TO_CHAPTER.items():
        if keyword in query:
            matched_chapters.update(chapter_names)
    
    if not matched_chapters:
        return None
    
    # 构建 $or 过滤条件
    or_conditions = []
    for chapter_name in matched_chapters:
        or_conditions.append({'chapter_path': {'$regex': re.escape(chapter_name)}})
    
    if len(or_conditions) == 1:
        return or_conditions[0]
    
    return {'$or': or_conditions}


# ====== 原有切分函数 ======

def split_documents(documents, split_mode: str = "hierarchy"):
    """切分文档
    
    Args:
        documents: 文档列表
        split_mode: 切分模式
            - "hierarchy" (默认): 层级感知切分（章/节/款）
            - "chapter": 按章切分（仅第X章，保持章节完整性）
            - "character": 纯字符切分（回退方案）
    """
    # 按章切分模式
    if split_mode == "chapter":
        try:
            chapter_splitter = ChapterLevelSplitter(
                max_chapter_chars=getattr(settings, "CHAPTER_MAX_CHARS", 8000),
                chapter_overlap=getattr(settings, "HIERARCHY_CHUNK_OVERLAP", 200),
                prepend_chapter_title=True,
                skip_toc=True,
            )
            result = chapter_splitter.split_documents(documents)
            if result:
                return result
        except Exception as e:
            logger.warning(f"按章切分失败: {e}，回退到层级感知切分")
    
    # 层级感知切分（默认）
    if split_mode in ("hierarchy", "chapter"):
        try:
            hierarchy_splitter = HierarchyAwareSplitter(
                chunk_size=getattr(settings, "HIERARCHY_CHUNK_SIZE", 1200),
                chunk_overlap=getattr(settings, "HIERARCHY_CHUNK_OVERLAP", 200),
            )
            result = hierarchy_splitter.split_documents(documents)
            if result:
                return result
        except Exception as e:
            logger.warning(f"层级感知切分失败: {e}，回退到字符切分")
    
    # 纯字符切分（最终回退）
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=getattr(settings, "CHUNK_SIZE", 800),
        chunk_overlap=getattr(settings, "CHUNK_OVERLAP", 100)
    )
    return splitter.split_documents(documents)


def should_use_token_splitting(documents):
    """
    判断是否应该使用Token分块策略
    结构化文本（如表格数据、代码等）适合使用Token分块
    """
    if not documents:
        return False
    
    for doc in documents[:10]:
        if 'file_type' in doc.metadata:
            filetype = doc.metadata['file_type'].lower()
            if filetype in ['csv', 'json', 'xml']:
                return True
        
        content = doc.page_content[:500]
        if ('{' in content and '}' in content and ':' in content) or \
           ('<' in content and '>' in content) or \
           (',' in content and '=' in content):
            return True
    
    return False


def split_documents_improved(documents, embedding_model=None, split_mode: str = "hierarchy"):
    """改进的文档切分函数
    
    Args:
        documents: 文档列表
        embedding_model: 可选的嵌入模型（用于语义切分）
        split_mode: 切分模式 - "hierarchy"(默认)/"chapter"/"character"
    """
    logger.info(f"开始切分文档，共 {len(documents)} 个文档，模式: {split_mode}")
    
    use_token_splitting = should_use_token_splitting(documents)
    
    if use_token_splitting:
        logger.info("使用Token分块策略")
        splitter = TokenTextSplitter(
            chunk_size=getattr(settings, "TOKEN_CHUNK_SIZE", 512),
            chunk_overlap=getattr(settings, "TOKEN_CHUNK_OVERLAP", 80)
        )
    elif embedding_model:
        logger.info("使用语义分块策略")
        try:
            from langchain_experimental.text_splitter import SemanticChunker
            splitter = SemanticChunker(
                embedding_model,
                breakpoint_threshold_type="percentile"
            )
        except Exception as e:
            logger.warning(f"语义分块初始化失败: {e}，回退到字符分块")
            splitter = RecursiveCharacterTextSplitter(
                chunk_size=getattr(settings, "CHUNK_SIZE", 512),
                chunk_overlap=getattr(settings, "CHUNK_OVERLAP", 80)
            )
    else:
        # 使用层级/章节切分
        mode_label = "按章切分" if split_mode == "chapter" else "层级感知切分"
        logger.info(f"使用{mode_label}策略")
        return split_documents(documents, split_mode=split_mode)
    
    split_docs = splitter.split_documents(documents)
    
    for i, doc in enumerate(split_docs):
        if not hasattr(doc, 'metadata') or doc.metadata is None:
            doc.metadata = {}
            
        key_fields = ['source', 'filename', 'company_name', 'source_path', 'file_type', 'filetype']
        for field in key_fields:
            if field not in doc.metadata or not doc.metadata[field]:
                original_index = min(i, len(documents) - 1)
                if hasattr(documents[original_index], 'metadata') and documents[original_index].metadata:
                    if field in documents[original_index].metadata:
                        doc.metadata[field] = documents[original_index].metadata[field]
    
    logger.info(f"文档切分完成，共生成 {len(split_docs)} 个文本块")
    return split_docs
