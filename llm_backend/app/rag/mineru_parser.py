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
    使用 PyMuPDF 解析原生 PDF（快速）
    """
    import fitz
    
    try:
        doc = fitz.open(pdf_path)
        content_parts = []
        
        for page_num in range(doc.page_count):
            page = doc[page_num]
            text = page.get_text("text")
            
            # 尝试提取更丰富的文本块信息
            blocks = page.get_text("blocks")
            images = page.get_images()
            
            page_content = f"## 第 {page_num + 1} 页\n\n{text}"
            content_parts.append(page_content)
        
        content = "\n\n---\n\n".join(content_parts)
        page_count = doc.page_count
        doc.close()
        
        # 保存 Markdown
        pdf_name = Path(pdf_path).stem
        md_path = output_dir / f"{pdf_name}_pymupdf.md"
        
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(content)
        
        # 统计
        table_count = 0  # PyMuPDF 不解析表格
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
