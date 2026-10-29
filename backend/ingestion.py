# -*- coding: utf-8 -*-
import os
import re
from langchain_community.document_loaders import PyPDFLoader, TextLoader, Docx2txtLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_ollama import OllamaEmbeddings
from langchain_pinecone import PineconeVectorStore
from langchain_core.documents import Document

# --- CONFIGURATION ---
from dotenv import load_dotenv
load_dotenv()

PINECONE_KEY = os.environ.get("PINECONE_API_KEY", "")
INDEX_NAME = os.environ.get("PINECONE_INDEX_NAME", "nexus-db")
EMBEDDING_MODEL = os.environ.get("EMBEDDING_MODEL", "nomic-embed-text")

if PINECONE_KEY:
    os.environ["PINECONE_API_KEY"] = PINECONE_KEY


def load_pptx(file_path):
    """Extract text from PowerPoint, one Document per slide with slide number."""
    try:
        from pptx import Presentation
    except ImportError:
        raise ImportError("python-pptx is required: pip install python-pptx")

    prs = Presentation(file_path)
    docs = []
    for slide_num, slide in enumerate(prs.slides, start=1):
        text_parts = []
        for shape in slide.shapes:
            if hasattr(shape, "text") and shape.text.strip():
                text_parts.append(shape.text.strip())
        combined = "\n".join(text_parts)
        if combined:
            docs.append(Document(
                page_content=combined,
                metadata={"page": slide_num, "slide": slide_num}
            ))
    return docs


def load_xlsx(file_path):
    """Extract text from Excel, one Document per sheet row-block with sheet name."""
    try:
        import openpyxl
    except ImportError:
        raise ImportError("openpyxl is required: pip install openpyxl")

    wb = openpyxl.load_workbook(file_path, data_only=True)
    docs = []
    for sheet in wb.worksheets:
        rows_text = []
        for row in sheet.iter_rows(values_only=True):
            row_str = "\t".join([str(cell) if cell is not None else "" for cell in row])
            if row_str.strip():
                rows_text.append(row_str)
        combined = "\n".join(rows_text)
        if combined:
            docs.append(Document(
                page_content=combined,
                metadata={"page": 1, "sheet": sheet.title}
            ))
    return docs


def load_xls(file_path):
    """Extract text from legacy .xls files."""
    try:
        import xlrd
    except ImportError:
        raise ImportError("xlrd is required: pip install xlrd")

    wb = xlrd.open_workbook(file_path)
    docs = []
    for sheet in wb.sheets():
        rows_text = []
        for row_idx in range(sheet.nrows):
            row_str = "\t".join([str(sheet.cell_value(row_idx, col)) for col in range(sheet.ncols)])
            if row_str.strip():
                rows_text.append(row_str)
        combined = "\n".join(rows_text)
        if combined:
            docs.append(Document(
                page_content=combined,
                metadata={"page": 1, "sheet": sheet.name}
            ))
    return docs


def ingest_file(file_path, user_role="manager", category="General"):
    """
    Reads a file (PDF, DOCX, TXT, PPTX, XLSX, XLS), tags it with metadata
    including source filename and page/slide/sheet numbers, and saves to Pinecone.
    """
    try:
        ext = os.path.splitext(file_path)[1].lower()
        basename = os.path.basename(file_path)
        print(f"[INGEST] Reading: {basename} (ext={ext}) | Category: {category}")

        # 1. Load docs with appropriate loader
        if ext == ".pdf":
            loader = PyPDFLoader(file_path)
            docs = loader.load()
            # PyPDFLoader already sets metadata['page'] (0-indexed), convert to 1-indexed
            for doc in docs:
                raw_page = doc.metadata.get("page", 0)
                doc.metadata["page"] = raw_page + 1 if isinstance(raw_page, int) else 1

        elif ext == ".txt":
            loader = TextLoader(file_path, encoding="utf-8")
            docs = loader.load()
            for doc in docs:
                doc.metadata["page"] = 1

        elif ext == ".docx":
            loader = Docx2txtLoader(file_path)
            docs = loader.load()
            for doc in docs:
                doc.metadata["page"] = 1

        elif ext in (".pptx", ".ppt"):
            docs = load_pptx(file_path)

        elif ext == ".xlsx":
            docs = load_xlsx(file_path)

        elif ext == ".xls":
            docs = load_xls(file_path)

        else:
            return False, f"Unsupported file format '{ext}'. Supported: PDF, DOCX, TXT, PPTX, XLSX, XLS."

        if not docs:
            return False, "Document is empty or unreadable."

        # 2. Stamp every chunk with universal metadata
        for doc in docs:
            doc.metadata["source"] = basename
            doc.metadata["role"]   = user_role
            doc.metadata["category"] = category
            # Ensure page always exists
            if "page" not in doc.metadata:
                doc.metadata["page"] = 1

        # 3. Split into chunks preserving metadata
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=150,
            separators=["\n\n", "\n", ". ", " ", ""]
        )
        split_docs = text_splitter.split_documents(docs)

        if not split_docs:
            return False, "No text content found after splitting."

        # 4. Embed and push to Pinecone
        embeddings = OllamaEmbeddings(model=EMBEDDING_MODEL)
        vectorstore = PineconeVectorStore(index_name=INDEX_NAME, embedding=embeddings)
        vectorstore.add_documents(split_docs)

        print(f"[INGEST] OK: {basename} -> {len(split_docs)} chunks indexed.")
        return True, "Success"

    except Exception as e:
        print(f"[INGEST ERROR] {file_path}: {str(e)}")
        return False, str(e)