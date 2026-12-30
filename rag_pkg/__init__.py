"""
rag_pkg：RAG 工程化包（第7周产出）。

把第5~6周散落在根目录的手写 RAG（mini_rag / rag_core / guard_engine）
重构成分层结构，每层只干一件事，可单独替换、单独测试。

分层：
  loader     —— 文档加载（md / excel / word → Document）
  chunker    —— 分块（Document → 带元数据的 Chunk）
  retriever  —— 检索（复用 vector_store，支持 where 过滤）
  generator  —— 生成（拼 Prompt + 调 LLM + 三道闸）
  pipeline   —— 编排（build / ask 一行调用）

Java 对照：一个标准的分层应用
  loader≈DAO 数据接入层  chunker≈ETL  retriever≈Repository  generator≈Service  pipeline≈Facade
"""

from .loader import Document, load_markdown_dir
from .chunker import chunk_documents
from .retriever import Retriever
from .generator import Generator
from .pipeline import RAGPipeline, build_default
from .office_loader import load_excel, load_word, load_any

__all__ = [
    "Document",
    "load_markdown_dir",
    "load_excel",
    "load_word",
    "load_any",
    "chunk_documents",
    "Retriever",
    "Generator",
    "RAGPipeline",
    "build_default",
]
