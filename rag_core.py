"""
本周公共 RAG 引擎：复用第5周的 embedding / chunker / vector_store，
把"读文档 -> 分块 -> 建库"封装成一行，供第6周各调优脚本复用。

Java 对照：相当于一个 @Service，把散落的建库步骤收拢成统一入口。
"""

from pathlib import Path

from embedding import embed
from chunker import split_by_size
from vector_store import VectorStore

BASE = Path(__file__).parent
DOC_DIR = BASE / "sample_docs"
CHUNK_SIZE = 250
OVERLAP = 40


def load_docs(doc_dir: Path = DOC_DIR) -> list[tuple[str, str]]:
    """读目录下所有 .md，返回 [(文件名, 正文)]。"""
    if not doc_dir.exists():
        return []
    return [
        (p.name, p.read_text(encoding="utf-8"))
        for p in sorted(doc_dir.glob("*.md"))
    ]


def build_store(doc_dir: Path = DOC_DIR, size=CHUNK_SIZE, overlap=OVERLAP):
    """
    建库：读文档 -> 每份分块 -> 向量化 -> 存入 VectorStore。
    返回 (store, all_chunks, all_metas)。
    """
    store = VectorStore()
    all_chunks: list[str] = []
    all_metas: list[dict] = []

    for name, text in load_docs(doc_dir):
        chunks = split_by_size(text, size=size, overlap=overlap)
        if not chunks:
            continue
        vectors = embed(chunks)
        metas = [
            {"source": name, "chunk": i, "text": c}
            for i, c in enumerate(chunks)
        ]
        store.add(chunks, vectors, metas)
        all_chunks.extend(chunks)
        all_metas.extend(metas)

    return store, all_chunks, all_metas


if __name__ == "__main__":
    print("rag_core.py 自检")
    store, chunks, metas = build_store()
    print(f"文档数: {len(load_docs())}  向量块数: {len(store)}")
    r = store.query("接口联调延迟", top_k=2)
    for h in r:
        print(f"  [{h['score']:.3f}] {h['metadata']['source']}: {h['document'][:30]}...")
