"""文档加载与保存（知识库上传共用）。"""

import io
import shutil
from pathlib import Path
from typing import List

import fitz
import pytesseract
from fastapi import UploadFile
from langchain_community.document_loaders import (
    PyPDFLoader,
    TextLoader,
    UnstructuredCSVLoader,
    UnstructuredExcelLoader,
    UnstructuredFileLoader,
    UnstructuredPowerPointLoader,
    UnstructuredWordDocumentLoader,
)
from langchain_core.documents import Document
from PIL import Image

from app.core.logger import get_logger

logger = get_logger("rag.document_io")

UPLOADS_DIR = Path("uploads")
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = {
    ".pdf", ".txt", ".doc", ".docx",
    ".md", ".markdown",
    ".ppt", ".pptx",
    ".xls", ".xlsx",
    ".csv",
}


def is_pdf_scanned(file_path: str) -> bool:
    try:
        doc = fitz.open(file_path)
        text_content = ""
        pages_to_check = min(3, doc.page_count)
        for page_num in range(pages_to_check):
            page = doc.load_page(page_num)
            text_content += page.get_text()
        doc.close()
        return len(text_content.strip()) < 100
    except Exception as e:
        logger.error(f"Error checking if PDF is scanned: {e}")
        return False


def extract_text_from_scanned_pdf(file_path: str) -> str:
    try:
        doc = fitz.open(file_path)
        text = ""
        for page_num in range(doc.page_count):
            page = doc.load_page(page_num)
            pix = page.get_pixmap()
            img_data = pix.tobytes("ppm")
            img = Image.open(io.BytesIO(img_data))
            page_text = pytesseract.image_to_string(img, lang="chi_sim+eng")
            text += f"--- Page {page_num + 1} ---\n{page_text}\n\n"
        doc.close()
        return text
    except Exception as e:
        logger.error(f"Error extracting text from scanned PDF: {e}")
        return ""


def save_document_file(file: UploadFile, save_path: Path) -> bool:
    try:
        save_path.parent.mkdir(parents=True, exist_ok=True)
        with open(save_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        return True
    except Exception as e:
        logger.error(f"Error saving file {file.filename}: {e}")
        return False


def load_document(file_path: Path, file_extension: str) -> List[Document]:
    try:
        if file_extension == ".pdf":
            if is_pdf_scanned(str(file_path)):
                logger.info(f"PDF {file_path} is scanned, using OCR")
                text = extract_text_from_scanned_pdf(str(file_path))
                if text:
                    return [
                        Document(
                            page_content=text,
                            metadata={
                                "source": str(file_path),
                                "filename": file_path.name,
                                "filetype": "pdf_scanned",
                            },
                        )
                    ]
                logger.warning(f"OCR failed for scanned PDF {file_path}")
                return []
            return PyPDFLoader(str(file_path)).load()
        if file_extension == ".txt":
            return TextLoader(str(file_path), encoding="utf-8").load()
        if file_extension in [".doc", ".docx"]:
            return UnstructuredWordDocumentLoader(str(file_path)).load()
        if file_extension in [".md", ".markdown"]:
            return TextLoader(str(file_path), encoding="utf-8").load()
        if file_extension in [".ppt", ".pptx"]:
            return UnstructuredPowerPointLoader(str(file_path)).load()
        if file_extension in [".xls", ".xlsx"]:
            return UnstructuredExcelLoader(str(file_path)).load()
        if file_extension == ".csv":
            return UnstructuredCSVLoader(str(file_path)).load()
        return UnstructuredFileLoader(str(file_path)).load()
    except Exception as e:
        logger.error(f"Error loading document {file_path}: {e}")
        return []
