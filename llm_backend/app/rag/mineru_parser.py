"""
MinerU PDF 解析服务封装
用于将 PDF 文件转换为 Markdown 格式，保留表格、公式结构

依赖安装:
    pip install magic-pdf[full]

配置:
    - 需要在 ~/magic-pdf.json 配置模型路径
"""

import os
import time
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass

from langchain_core.documents import Document

from app.core.logger import get_logger

logger = get_logger("rag.mineru_parser")

# 解析结果缓存目录
PREVIEW_CACHE_DIR = Path("preview_cache")
PREVIEW_CACHE_DIR.mkdir(parents=True, exist_ok=True)

# Markdown 存储目录
MARKDOWN_CACHE_DIR = Path("markdown_cache")
MARKDOWN_CACHE_DIR.mkdir(parents=True, exist_ok=True)


@dataclass
class MineruParseResult:
    """MinerU 解析结果"""
    original_pdf: str
    markdown_path: str
    markdown_content: str
    page_count: int
    table_count: int
    image_count: int
    parse_time: float
    success: bool
    error_message: Optional[str] = None
    parse_method: str = "unknown"  # 新增：解析方式 "mineru" | "pymupdf"


def detect_if_scanned(pdf_path: str) -> Tuple[bool, str]:
    """
    检测 PDF 是否为扫描件
    
    Args:
        pdf_path: PDF 文件路径
        
    Returns:
        Tuple[bool, str]: (是否扫描件, 诊断信息)
    """
    import fitz
    
    try:
        doc = fitz.open(pdf_path)
        total_text_chars = 0
        total_pages = doc.page_count
        
        for page_num in range(min(total_pages, 5)):  # 只检查前5页
            page = doc[page_num]
            text = page.get_text("text")
            total_text_chars += len(text.strip())
        
        doc.close()
        
        avg_chars_per_page = total_text_chars / min(total_pages, 5)
        
        if avg_chars_per_page < 50:
            return True, f"扫描件检测：平均每页 {avg_chars_per_page:.1f} 个字符（阈值<50）"
        else:
            return False, f"原生PDF检测：平均每页 {avg_chars_per_page:.1f} 个字符"
            
    except Exception as e:
        return True, f"检测失败，默认使用 MinerU: {e}"


def parse_pdf_smart(
    pdf_path: str,
    force_method: str = None,
    output_dir: Path = None,
    lang: str = "zh"
) -> MineruParseResult:
    """
    智能 PDF 解析：自动检测类型并选择最佳解析方式
    
    策略：
    - 扫描件（无文字层）→ MinerU OCR
    - 原生 PDF（有文字层）→ PyMuPDF 直接提取
    
    Args:
        pdf_path: PDF 文件路径
        force_method: 强制解析方式 "mineru" | "pymupdf" | None（自动）
        output_dir: 输出目录
        lang: 文档语言
        
    Returns:
        MineruParseResult: 解析结果
    """
    start_time = time.time()
    
    if output_dir is None:
        output_dir = MARKDOWN_CACHE_DIR
    output_dir.mkdir(parents=True, exist_ok=True)
    
    pdf_file = Path(pdf_path)
    if not pdf_file.exists():
        return MineruParseResult(
            original_pdf=pdf_path,
            markdown_path="",
            markdown_content="",
            page_count=0,
            table_count=0,
            image_count=0,
            parse_time=time.time() - start_time,
            success=False,
            error_message=f"PDF 文件不存在: {pdf_path}",
            parse_method="none"
        )
    
    # 自动检测或强制选择解析方式
    if force_method == "mineru":
        is_scanned = True
        detection_reason = "强制使用 MinerU"
    elif force_method == "pymupdf":
        is_scanned = False
        detection_reason = "强制使用 PyMuPDF"
    else:
        is_scanned, detection_reason = detect_if_scanned(pdf_path)
    
    logger.info(f"PDF 解析策略: {detection_reason}")
    
    if is_scanned:
        # 扫描件使用 MinerU
        parser = get_mineru_parser()
        result = parser.parse_pdf(pdf_path, output_dir, lang)
        result.parse_method = "mineru"
        return result
    else:
        # 原生 PDF 使用 PyMuPDF
        return _parse_with_pymupdf(pdf_path, output_dir, start_time)


def _parse_with_pymupdf(pdf_path: str, output_dir: Path, start_time: float) -> MineruParseResult:
    """
    使用 PyMuPDF 解析原生 PDF（快速），保留章节标题结构

    策略：
    1. 提取 PDF 书签（TOC）作为标题锚点
    2. 逐页按文本 span 提取，检测字体大小确定标题
    3. 标题单独一行输出，确保层级感知切分器能正确识别
    """
    import fitz
    import re
    from collections import Counter

    # 标题正则（仅用于字号正常时的高置信度模式匹配，字号检测优先）
    _HEADING_CHAPTER_RE = re.compile(r'^第[一二三四五六七八九十百千]+[章篇部]\s+')
    _HEADING_SECTION_RE = re.compile(r'^第[一二三四五六七八九十百千]+节\s+')

    # 清洗目录行中的省略号和页码：如 "第五章  发行人基本情况............ 34" → "第五章  发行人基本情况"
    _TOC_CLEAN_RE = re.compile(r'[.。…]{3,}\s*\d*\s*$')

    def _clean_heading(text: str) -> str:
        """清洗标题文本，移除目录页的省略号和页码"""
        return _TOC_CLEAN_RE.sub('', text).strip()

    def _merge_lines(lines: list) -> str:
        """合并多行为完整段落文本，自动处理跨行断字（中文连字，英文加空格）"""
        if not lines:
            return ""
        result = lines[0]
        for i in range(1, len(lines)):
            prev = lines[i - 1][-1] if lines[i - 1] else ''
            curr = lines[i][0] if lines[i] else ''
            # 判断是否需要加空格：如果上一行末尾和当前行开头都是英文字母
            if prev.isascii() and curr.isascii() and prev.isalpha() and curr.isalpha():
                result += ' ' + lines[i]
            else:
                result += lines[i]
        return result

    def _flush_para(para_lines: list, counter: int, skip_marker: bool = False) -> tuple:
        """flush 当前段落，生成带段落序号的 markdown 块

        段落格式: \n\n<!-- ¶{counter} -->\n{合并文本}\n\n
        HTML 注释标记在渲染时不可见，但方便按段落切分和追踪。
        注意：形如 '一、' / '（一）' 的标题行也通过此函数输出（视为有编号的段落入口）。

        Args:
            skip_marker: 为 True 时不添加段落序号标记（用于目录区域）

        Returns:
            (content_str, new_counter): 输出内容与更新后的计数器
        """
        if not para_lines:
            return "", counter
        if not skip_marker:
            counter += 1
        merged = _merge_lines(para_lines)
        if skip_marker:
            result = f"\n\n{merged}\n\n"
        else:
            result = f"\n\n<!-- ¶{counter} -->\n{merged}\n\n"
        return result, counter

    def _parse_table_block(block: str) -> tuple:
        """解析 markdown 表格块，返回 (header, separator, data_rows)
        header: '列1|列2|...' (无外侧 |)
        separator: '---|---|---'
        data_rows: ['单元格1|单元格2|...', ...]
        """
        lines = [l.strip() for l in block.strip().split('\n') if l.strip()]
        if len(lines) < 2:
            return None

        # 去掉外侧 |
        def _strip_outer(s):
            if s.startswith('|'):
                s = s[1:]
            if s.endswith('|'):
                s = s[:-1]
            return s

        header = _strip_outer(lines[0])
        header_cols = len(header.split('|'))

        # 找分隔行
        sep_idx = -1
        for i, line in enumerate(lines):
            if re.match(r'^\|?\s*[-:]+(\s*\|\s*[-:]+)+\s*\|?\s*$', line):
                sep_idx = i
                break

        if sep_idx == -1:
            return None

        sep = _strip_outer(lines[sep_idx])
        data_rows = [_strip_outer(l) for l in lines[sep_idx + 1:] if _strip_outer(l)]
        return header, sep, data_rows

    def _is_unit_caption(header: str) -> bool:
        """判断表头行是否为单位/金额标注（如 '单位：百万元'），而非真正的列名"""
        h = header.strip().strip('|').strip()
        # 只有当首列包含"单位"或"金额"且无明显列名特征时判定为单位行
        first_col = h.split('|')[0].strip()
        return ('单位' in first_col or '金额' in first_col) and len(first_col) < 20

    def _build_table(header: str, data_rows: list) -> str:
        """从表头和数据行构建完整的 markdown 表格"""
        cols = len(header.split('|'))
        sep = '|'.join(['---'] * cols)
        lines = [f"| {header} |", f"| {sep} |"]
        for row in data_rows:
            lines.append(f"| {row} |")
        return '\n'.join(lines)

    def _merge_cross_page_tables(content: str) -> str:
        """合并跨页表格：相邻的同列数表格视为同一表格的跨页延续
        同时处理单位行误作表头的情况（如 '单位：百万元' 不应作为表头首行）
        """
        # 按 \n\n 分割内容块
        blocks = re.split(r'(\n{2,})', content)
        result = []
        prev_table_data = None  # (header, data_rows) 上一个表格的结构

        i = 0
        while i < len(blocks):
            block = blocks[i]
            is_separator = re.match(r'^\n{2,}$', block)

            if is_separator or not block.strip().startswith('|'):
                # 非表格块：flush 上一个表格
                if prev_table_data:
                    result.append(_build_table(*prev_table_data))
                    prev_table_data = None
                result.append(block)
                i += 1
                continue

            # 表格块
            parsed = _parse_table_block(block)
            if not parsed:
                if prev_table_data:
                    result.append(_build_table(*prev_table_data))
                    prev_table_data = None
                result.append(block)
                i += 1
                continue

            header, sep, data_rows = parsed
            header_cols = len(header.split('|'))

            # 处理单位行误作表头
            if _is_unit_caption(header) and data_rows:
                header = data_rows[0]
                data_rows = data_rows[1:]
                header_cols = len(header.split('|'))

            if prev_table_data:
                prev_header, prev_rows = prev_table_data
                prev_cols = len(prev_header.split('|'))
                if header_cols == prev_cols and data_rows:
                    # 跨页续表：跳过新表头，直接追加数据行
                    prev_rows.extend(data_rows)
                    i += 1
                    continue
                else:
                    # 列数不匹配，flush 旧表，开始新表
                    result.append(_build_table(*prev_table_data))

            prev_table_data = (header, data_rows)
            i += 1

        # flush 最后一个表格
        if prev_table_data:
            result.append(_build_table(*prev_table_data))

        return ''.join(result)

    try:
        doc = fitz.open(pdf_path)

        # 1. 提取 PDF 书签（目录大纲）
        toc = doc.get_toc()  # [[level, title, page_number(1-based)], ...]
        # 按 page_number 索引，方便后续查找
        toc_by_page = {}
        for level, title, pn in toc:
            toc_by_page.setdefault(pn, []).append((level, title))

        # 2. 统计全文字体大小，确定正文字号
        font_size_counter = Counter()
        for page_num in range(doc.page_count):
            page = doc[page_num]
            for block in page.get_text("dict")["blocks"]:
                if block["type"] != 0:
                    continue
                for line in block["lines"]:
                    for span in line["spans"]:
                        text = span["text"].strip()
                        if text and len(text) > 5:
                            font_size_counter[round(span["size"], 1)] += 1

        body_font_size = font_size_counter.most_common(1)[0][0] if font_size_counter else 10.0

        # 2.5 检测封面页：首页平均字号远大于正文 + 无章标题模式
        _cover_pages = set()
        if doc.page_count > 0:
            page0 = doc[0]
            cover_font_sum = 0.0
            cover_font_count = 0
            has_chapter_pattern = False
            for block in page0.get_text("dict")["blocks"]:
                if block["type"] != 0:
                    continue
                for line in block["lines"]:
                    line_text = "".join(s["text"] for s in line["spans"]).strip()
                    if _HEADING_CHAPTER_RE.match(line_text) or _HEADING_SECTION_RE.match(line_text):
                        has_chapter_pattern = True
                    for span in line["spans"]:
                        if span["text"].strip():
                            cover_font_sum += span["size"]
                            cover_font_count += 1
            if cover_font_count > 0:
                avg_cover_font = cover_font_sum / cover_font_count
                if avg_cover_font > body_font_size * 1.3 and not has_chapter_pattern:
                    _cover_pages.add(0)  # page_num 0-indexed

        # 3. 预扫描：统计页眉文本（出现频率极高的行 = 页眉/页脚）
        header_counter = Counter()
        for page_num in range(min(doc.page_count, 100)):  # 采样前100页
            page = doc[page_num]
            for block in page.get_text("dict")["blocks"]:
                if block["type"] != 0:
                    continue
                for line in block["lines"]:
                    line_text = "".join(s["text"] for s in line["spans"]).strip()
                    if line_text and len(line_text) > 5:
                        header_counter[line_text] += 1
        # 出现超过 30% 采样页的行视为页眉/页脚
        _page_headers = {t for t, c in header_counter.items() if c >= 30}

        # 页码行正则：如 "1-1-i", "1-1-1", "第 1 页" 等
        _PAGE_NUM_RE = re.compile(r'^[\d\-iIlLvVxXcC]+$')

        # 4. 逐页提取，检测标题、提取表格、合并段落
        content_parts = []
        total_tables = 0
        current_para_lines = []  # 段落状态跨 block 继承
        prev_line_end = True      # 首行视为新段落起点
        global_para_counter = 0   # 全文段落序号计数器
        in_toc = True             # 前导目录区域标记，遇到首个章标题后置 False

        for page_num in range(doc.page_count):
            page = doc[page_num]
            page_num_1based = page_num + 1

            # 插入本页的书签标题（独立行，确保 splitter 正则能匹配）
            for level, title in toc_by_page.get(page_num_1based, []):
                clean_title = _clean_heading(title)
                if clean_title:
                    # 先 flush 当前段落（带段落序号）
                    flushed, global_para_counter = _flush_para(current_para_lines, global_para_counter, skip_marker=in_toc)
                    if flushed:
                        content_parts.append(flushed)
                    current_para_lines = []
                    # 用 PDF 书签层级作为 # 数量
                    content_parts.append(f"\n\n{'#' * level} {clean_title}\n\n")
                    prev_line_end = True

            # 提取本页表格区域（用于排除表格内文本的重复提取）
            tables = None
            try:
                tables = page.find_tables()
                table_bboxes = [t.bbox for t in tables.tables] if tables.tables else []
            except Exception:
                table_bboxes = []

            # 辅助函数：判断 point 是否落在某个表格区域内
            def _in_table(x: float, y: float) -> bool:
                for bx0, by0, bx1, by1 in table_bboxes:
                    if bx0 - 2 <= x <= bx1 + 2 and by0 - 2 <= y <= by1 + 2:
                        return True
                return False

            # 收集本页所有内容元素（表格 + 文本块），按 y 坐标排序后交错输出
            page_elements = []  # [(y_top, type, data), ...]

            # 收集表格元素
            if tables and table_bboxes:
                try:
                    for tbl in tables.tables:
                        md_table = tbl.to_markdown()
                        if md_table and md_table.strip():
                            total_tables += 1
                            # 用表格 bbox 的 top 坐标排序
                            page_elements.append((tbl.bbox[1], "table", md_table.strip()))
                except Exception:
                    pass

            # 收集文本块元素
            for block in page.get_text("dict")["blocks"]:
                if block["type"] != 0:  # 跳过图片块
                    continue

                # 如果整个 block 在表格区域内，跳过（已由表格提取处理）
                block_bbox = block["bbox"]
                if _in_table((block_bbox[0] + block_bbox[2]) / 2, (block_bbox[1] + block_bbox[3]) / 2):
                    continue

                # 收集该 block 中不在表格内的行
                block_lines = []
                for line in block["lines"]:
                    line_y = (line["bbox"][1] + line["bbox"][3]) / 2
                    line_x = (line["bbox"][0] + line["bbox"][2]) / 2
                    if _in_table(line_x, line_y):
                        continue
                    block_lines.append(line)

                if block_lines:
                    # 用 block 的 top 坐标排序
                    page_elements.append((block_bbox[1], "text", block_lines))

            # 按 y 坐标从上到下排序
            page_elements.sort(key=lambda e: e[0])

            # 按排序顺序输出（每页去重，避免封面上重复行）
            _seen_page_lines = set()
            for _, elem_type, elem_data in page_elements:
                if elem_type == "table":
                    # flush 当前段落（带段落序号），再输出表格
                    flushed, global_para_counter = _flush_para(current_para_lines, global_para_counter, skip_marker=in_toc)
                    if flushed:
                        content_parts.append(flushed)
                    current_para_lines = []
                    content_parts.append(f"\n\n{elem_data}\n\n")
                    prev_line_end = True
                else:
                    # elem_data 是 line 列表
                    for line in elem_data:
                        spans_text = []
                        max_font_size = 0.0
                        all_bold = True
                        for span in line["spans"]:
                            t = span["text"]
                            spans_text.append(t)
                            fs = round(span["size"], 1)
                            if t.strip():
                                max_font_size = max(max_font_size, fs)
                                is_bold = bool(span.get("flags", 0) & (1 << 4))
                                if not is_bold:
                                    all_bold = False

                        line_text = "".join(spans_text).strip()
                        if not line_text:
                            continue

                        # 过滤页眉/页脚
                        if line_text in _page_headers or _PAGE_NUM_RE.match(line_text):
                            continue

                        # 清洗目录行的省略号和页码
                        line_text = _clean_heading(line_text)
                        if not line_text:
                            continue

                        # 同页去重（避免封面上同一行出现多次）
                        if line_text in _seen_page_lines:
                            continue
                        _seen_page_lines.add(line_text)

                        # 标题检测逻辑
                        # 优先级：特定模式（第X章/第X节）> 字号 > 加粗
                        is_heading = False
                        heading_level = 0

                        font_ratio = max_font_size / body_font_size if body_font_size > 0 else 1.0

                        # (a) "第X章" / "第X节" 始终是标题（结构模式优先）
                        if _HEADING_CHAPTER_RE.match(line_text):
                            is_heading = True
                            heading_level = 1
                        elif _HEADING_SECTION_RE.match(line_text):
                            is_heading = True
                            heading_level = 2

                        # 封面页跳过字号和加粗检测，避免所有大字都被误判为标题
                        elif page_num not in _cover_pages:
                            # (b) 字号显著大于正文 → 标题
                            if font_ratio >= 1.3 and len(line_text) < 80:
                                is_heading = True
                                if font_ratio >= 1.6:
                                    heading_level = 1
                                elif font_ratio >= 1.4:
                                    heading_level = 2
                                else:
                                    heading_level = 3

                            # (c) 加粗短行 → 标题（如 "一、xxx" 加粗样式）
                            elif all_bold and font_ratio >= 1.0 and len(line_text) < 60:
                                is_heading = True
                                heading_level = 3

                        if is_heading and heading_level > 0:
                            # 遇到首个章标题时，标记离开目录区域
                            if in_toc and heading_level == 1:
                                in_toc = False

                            # 先把当前段落 flush（带段落序号，目录区域不加标记）
                            flushed, global_para_counter = _flush_para(
                                current_para_lines, global_para_counter,
                                skip_marker=in_toc
                            )
                            if flushed:
                                content_parts.append(flushed)
                            current_para_lines = []
                            # 标题独立成行，加 # 前缀标记层级
                            content_parts.append(f"\n\n{'#' * heading_level} {line_text}\n\n")
                            prev_line_end = True  # 标题后新起段落
                        else:
                            # 段落合并逻辑：
                            # 如果当前行是标题格式开头（如 "（一）"、"1."）或上一行以句末标点结尾，
                            # 则开始新段落；否则续接上一行
                            is_para_start = (
                                not current_para_lines  # 空段落，首行
                                or re.match(r'^[（(]\s*[一二三四五六七八九十\d]+\s*[）)]', line_text)  # （一）开头
                                or re.match(r'^(?<!\d)\d{1,2}[、.．]\s+\S', line_text)  # 1、开头（仅整数编号）
                                or prev_line_end  # 上一行以句末标点结尾
                            )

                            if is_para_start:
                                if current_para_lines:
                                    flushed, global_para_counter = _flush_para(current_para_lines, global_para_counter, skip_marker=in_toc)
                                    if flushed:
                                        content_parts.append(flushed)
                                current_para_lines = [line_text]
                            else:
                                current_para_lines.append(line_text)

                            # 判断本行是否以句末标点结尾（仅强句末标点，不包括；：、等）
                            prev_line_end = bool(re.search(r'[。！？…]$', line_text))

            # 页结束不 flush — 保留跨页段落到下一页继续合并
            # （最终 flush 在文档结束后执行）

        # 文档结束，flush 最后一个段落
        if current_para_lines:
            flushed, global_para_counter = _flush_para(current_para_lines, global_para_counter, skip_marker=in_toc)
            if flushed:
                content_parts.append(flushed)

        page_count = doc.page_count
        doc.close()

        # 合并 & 清洗
        content = "\n".join(content_parts)
        content = _merge_cross_page_tables(content)
        content = re.sub(r'\n{4,}', '\n\n\n', content).strip()

        # 保存 Markdown（不加 _pymupdf 后缀，由调用方决定最终文件名）
        pdf_name = Path(pdf_path).stem
        md_path = output_dir / f"{pdf_name}.md"

        with open(md_path, "w", encoding="utf-8") as f:
            f.write(content)

        # 统计
        table_count = total_tables
        image_count = content.count("!")

        return MineruParseResult(
            original_pdf=pdf_path,
            markdown_path=str(md_path),
            markdown_content=content,
            page_count=page_count,
            table_count=table_count,
            image_count=image_count,
            parse_time=time.time() - start_time,
            success=True,
            parse_method="pymupdf"
        )

    except Exception as e:
        logger.error(f"PyMuPDF 解析失败: {e}")
        return MineruParseResult(
            original_pdf=pdf_path,
            markdown_path="",
            markdown_content="",
            page_count=0,
            table_count=0,
            image_count=0,
            parse_time=time.time() - start_time,
            success=False,
            error_message=str(e),
            parse_method="pymupdf"
        )


class MineruParser:
    """
    MinerU PDF 解析器封装类 (magic-pdf 1.3+)
    
    支持功能:
    - PDF 转 Markdown
    - 表格识别提取
    - 公式识别
    - 多语言 OCR
    - 页级解析结果
    """
    
    def __init__(self, model_path: str = None, device: str = "cpu"):
        """
        初始化 MinerU 解析器
        
        Args:
            model_path: 模型路径，默认使用本地模型
            device: 设备类型 "cuda" 或 "cpu"
        """
        self.model_path = model_path
        self.device = device
        self._initialized = False
        self._parser = None
        
    def _lazy_init(self):
        """延迟初始化，避免启动时加载模型"""
        if self._initialized:
            return True
            
        try:
            # magic-pdf 1.3+ API
            from magic_pdf.data.dataset import PymuDocDataset
            from magic_pdf.model.doc_analyze_by_custom_model import doc_analyze
            
            self._parser = {
                "PymuDocDataset": PymuDocDataset,
                "doc_analyze": doc_analyze,
            }
            self._initialized = True
            logger.info("MinerU 解析器初始化成功")
            return True
        except ImportError as e:
            logger.warning(f"MinerU 未安装: {e}")
            logger.info("请运行: pip install magic-pdf[full]")
            return False
        except Exception as e:
            logger.error(f"MinerU 初始化失败: {e}")
            return False
    
    def is_available(self) -> bool:
        """检查 MinerU 是否可用"""
        return self._lazy_init()
    
    def parse_pdf(
        self, 
        pdf_path: str, 
        output_dir: Path = None,
        lang: str = "zh"
    ) -> MineruParseResult:
        """
        解析 PDF 文件并转换为 Markdown
        
        Args:
            pdf_path: PDF 文件路径
            output_dir: 输出目录，默认使用 markdown_cache
            lang: 文档语言，默认中文 "zh"
            
        Returns:
            MineruParseResult: 解析结果
        """
        start_time = time.time()
        
        if output_dir is None:
            output_dir = MARKDOWN_CACHE_DIR
        output_dir.mkdir(parents=True, exist_ok=True)
        
        if not self._lazy_init():
            return MineruParseResult(
                original_pdf=pdf_path,
                markdown_path="",
                markdown_content="",
                page_count=0,
                table_count=0,
                image_count=0,
                parse_time=time.time() - start_time,
                success=False,
                error_message="MinerU 未安装或初始化失败"
            )
        
        try:
            # 读取 PDF 文件
            pdf_file = Path(pdf_path)
            if not pdf_file.exists():
                return MineruParseResult(
                    original_pdf=pdf_path,
                    markdown_path="",
                    markdown_content="",
                    page_count=0,
                    table_count=0,
                    image_count=0,
                    parse_time=time.time() - start_time,
                    success=False,
                    error_message=f"PDF 文件不存在: {pdf_path}"
                )
            
            with open(pdf_path, 'rb') as f:
                pdf_bytes = f.read()
            
            # 使用 magic-pdf 1.3+ API
            from magic_pdf.data.dataset import PymuDocDataset
            from magic_pdf.model.doc_analyze_by_custom_model import doc_analyze
            from magic_pdf.operators.models import InferenceResult
            from magic_pdf.config.make_content_config import DropMode
            from magic_pdf.data.data_reader_writer import FileBasedDataWriter
            
            # 创建数据集
            ds = PymuDocDataset(pdf_bytes, lang=lang)
            
            # 创建输出目录
            pdf_name = pdf_file.stem
            local_image_dir = output_dir / pdf_name / "images"
            local_md_dir = output_dir / pdf_name
            local_image_dir.mkdir(parents=True, exist_ok=True)
            
            # 创建 writer
            image_writer = FileBasedDataWriter(str(local_image_dir))
            md_writer = FileBasedDataWriter(str(local_md_dir))
            
            # 执行分析
            infer_result = ds.apply(
                doc_analyze,
                ocr=True,
                lang=lang,
            )
            
            # 管道处理
            pipe_result = infer_result.pipe_ocr_mode(
                image_writer, debug_mode=False, lang=lang
            )
            
            # 导出 Markdown
            md_path = local_md_dir / f"{pdf_name}.md"
            pipe_result.dump_md(
                md_writer,
                f"{pdf_name}.md",
                os.path.basename(str(local_image_dir)),
                drop_mode=DropMode.NONE,
            )
            
            # 读取生成的内容
            if md_path.exists():
                with open(md_path, 'r', encoding='utf-8') as f:
                    content = f.read()
            else:
                content = ""
            
            # 统计信息
            table_count = content.count("|") // 10
            image_count = content.count("![]")
            
            return MineruParseResult(
                original_pdf=pdf_path,
                markdown_path=str(md_path),
                markdown_content=content,
                page_count=len(ds),
                table_count=table_count,
                image_count=image_count,
                parse_time=time.time() - start_time,
                success=True
            )
            
        except ImportError as e:
            logger.error(f"导入错误: {e}")
            return MineruParseResult(
                original_pdf=pdf_path,
                markdown_path="",
                markdown_content="",
                page_count=0,
                table_count=0,
                image_count=0,
                parse_time=time.time() - start_time,
                success=False,
                error_message=f"导入错误: {str(e)}"
            )
        except Exception as e:
            logger.error(f"PDF 解析失败: {e}")
            return MineruParseResult(
                original_pdf=pdf_path,
                markdown_path="",
                markdown_content="",
                page_count=0,
                table_count=0,
                image_count=0,
                parse_time=time.time() - start_time,
                success=False,
                error_message=str(e)
            )
    
    def _parse_fallback(self, pdf_path: str, output_md: str) -> Dict:
        """
        备选解析方案: 使用 PyMuPDF 基础解析
        当 MinerU 不可用时使用
        """
        import fitz
        
        try:
            doc = fitz.open(pdf_path)
            content_parts = []
            
            for page_num in range(doc.page_count):
                page = doc[page_num]
                text = page.get_text("text")
                content_parts.append(f"## 第 {page_num + 1} 页\n\n{text}")
            
            content = "\n\n---\n\n".join(content_parts)
            
            # 保存 Markdown
            if output_md:
                with open(output_md, "w", encoding="utf-8") as f:
                    f.write(content)
            
            return {
                "success": True,
                "page_count": doc.page_count,
                "table_count": 0,
                "image_count": 0,
                "content": content
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": f"备选解析失败: {e}"
            }
    
    def parse_and_index(
        self, 
        pdf_path: str,
        retriever = None
    ) -> Tuple[List[Document], MineruParseResult]:
        """
        解析 PDF 并返回文档列表（用于索引）
        
        Args:
            pdf_path: PDF 文件路径
            retriever: 向量检索器（可选）
            
        Returns:
            Tuple[List[Document], MineruParseResult]: 文档列表和解析结果
        """
        result = self.parse_pdf(pdf_path)
        
        if not result.success:
            return [], result
        
        # 简单的文本分割
        documents = []
        if result.markdown_content:
            # 按页分割
            pages = result.markdown_content.split("## 第 ")
            for i, page in enumerate(pages):
                if not page.strip():
                    continue
                    
                if i == 0:
                    # 第一部分（可能是开头的内容）
                    text = page
                else:
                    # 其他页面
                    parts = page.split("\n", 1)
                    if len(parts) > 1:
                        text = parts[1]
                    else:
                        text = page
                
                doc = Document(
                    page_content=text.strip(),
                    metadata={
                        "source": result.original_pdf,
                        "page": i,
                        "total_pages": result.page_count
                    }
                )
                documents.append(doc)
        
        return documents, result
    
    def get_parse_statistics(self, pdf_path: str) -> Dict:
        """
        获取 PDF 文件统计信息
        
        Args:
            pdf_path: PDF 文件路径
            
        Returns:
            Dict: 统计信息
        """
        import fitz
        
        try:
            doc = fitz.open(pdf_path)
            stats = {
                "page_count": doc.page_count,
                "file_size": Path(pdf_path).stat().st_size,
                "metadata": doc.metadata
            }
            doc.close()
            return stats
        except Exception as e:
            return {"error": str(e)}


# 全局单例
_mineru_parser: Optional[MineruParser] = None

def get_mineru_parser() -> MineruParser:
    """获取 MinerU 解析器单例"""
    global _mineru_parser
    if _mineru_parser is None:
        _mineru_parser = MineruParser()
    return _mineru_parser

def parse_pdf_with_mineru(pdf_path: str, **kwargs) -> MineruParseResult:
    """快捷函数: 使用 MinerU 解析 PDF"""
    return get_mineru_parser().parse_pdf(pdf_path, **kwargs)

def is_mineru_available() -> bool:
    """检查 MinerU 是否可用"""
    return get_mineru_parser().is_available()
