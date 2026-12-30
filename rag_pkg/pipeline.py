"""
编排层（Facade）：一行 build 建库，一行 ask 问答。

把 loader → chunker → retriever → generator 四层串起来，
对外只暴露两个方法，调用方不关心内部有几层。这是第7周模块化的最终形态：
第5周 mini_rag.py 里 100 行的全链路，在这里压缩成管线编排。

Java 对照：Facade 门面 / Application Service，给上层（以后是 FastAPI）一个简单入口。
"""

from pathlib import Path

from .loader import Document, load_markdown_dir
from .chunker import chunk_documents
from .retriever import Retriever
from .generator import Generator


class RAGPipeline:
    """RAG 管线：build() 建库，ask() 问答。"""

    def __init__(self, threshold: float = 0.20):
        self.retriever = Retriever()
        self.generator = Generator(threshold=threshold)
        self.chunks: list[dict] = []

    def build(
        self,
        docs: list[Document],
        size: int = 250,
        overlap: int = 40,
        by_heading: bool = False,
    ) -> "RAGPipeline":
        """建库：Document 列表 → 分块 → 向量化入库。返回 self 支持链式调用。"""
        self.chunks = chunk_documents(docs, size=size, overlap=overlap, by_heading=by_heading)
        self.retriever.add(self.chunks)
        return self

    def ask(
        self,
        question: str,
        top_k: int = 3,
        where: dict | None = None,
    ) -> dict:
        """问答：检索（可按 meta 过滤）→ 生成，返回统一结果。"""
        hits = self.retriever.query(question, top_k=top_k, where=where)
        result = self.generator.generate(question, hits)
        result["question"] = question
        result["top_k"] = top_k
        return result

    def __len__(self) -> int:
        return len(self.retriever)


def build_default(doc_dir: Path | str | None = None) -> RAGPipeline:
    """便捷函数：用 sample_docs 建一个默认管线，demo 用。"""
    if doc_dir is None:
        doc_dir = Path(__file__).parent.parent / "sample_docs"
    docs = load_markdown_dir(doc_dir, project="alpha")
    return RAGPipeline().build(docs)


if __name__ == "__main__":
    p = build_default()
    print(f"管线建库完成：{len(p)} 块")
    for q in ["接口联调延迟了几天？", "公司年假有几天？"]:
        r = p.ask(q)
        print(f"\n问：{q}")
        print(f"  决策={r['decision']}（{r['gate']}） top_score={r['top_score']:.3f}")
        print(f"  答：{r['answer'][:60]}...")
