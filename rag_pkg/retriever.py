"""
检索层：封装手写向量库，对外只暴露 query()。

复用第5周 vector_store.VectorStore，加上两个工程化能力：
  1. 建库时把 chunk 的 meta 原样带进去（权限隔离要按 project 过滤）
  2. query 支持 where 过滤，且返回结构统一（score / text / source / meta）

Java 对照：Repository 层，屏蔽底层存储（这里是手写向量库，
以后换 chromadb / 向量数据库只改这一层）。
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from embedding import embed  # noqa: E402
from vector_store import VectorStore  # noqa: E402


class Retriever:
    """向量检索器：add 建库，query 检索（可带 where 过滤）。"""

    def __init__(self):
        self.store = VectorStore()

    def add(self, chunks: list[dict]) -> None:
        """把 chunk_documents() 的输出灌进向量库。"""
        if not chunks:
            return
        texts = [c["text"] for c in chunks]
        vectors = embed(texts)
        metas = [
            {
                "source": c["source"],
                "chunk": c["chunk"],
                "text": c["text"],
                **c["meta"],  # project / type 等元数据一起存
            }
            for c in chunks
        ]
        self.store.add(texts, vectors, metas)

    def query(
        self,
        question: str,
        top_k: int = 3,
        where: dict | None = None,
    ) -> list[dict]:
        """检索，返回 [{score, text, source, chunk, meta}]，按相似度降序。"""
        hits = self.store.query(question, top_k=top_k, where=where)
        return [
            {
                "score": h["score"],
                "text": h["document"],
                "source": h["metadata"]["source"],
                "chunk": h["metadata"]["chunk"],
                "meta": h["metadata"],
            }
            for h in hits
        ]

    def __len__(self) -> int:
        return len(self.store)


if __name__ == "__main__":
    from .loader import load_markdown_dir
    from .chunker import chunk_documents

    docs = load_markdown_dir(Path(__file__).parent.parent / "sample_docs")
    chunks = chunk_documents(docs)
    r = Retriever()
    r.add(chunks)
    print(f"入库 {len(r)} 块")
    for h in r.query("接口联调延迟", top_k=2):
        print(f"  [{h['score']:.3f}] {h['source']}#{h['chunk']}: {h['text'][:30]}...")
