"""
分块层：Document → Chunk（带来源和元数据的文本块）。

和第5周 chunker.py 的区别：那一版只切纯文本、丢掉了来源信息；
这一版把 source / meta 一起带到每个块上，为后面的引用溯源和权限隔离打底。

Java 对照：ETL 里的 Transform，把原始数据切成带标签的标准片。
"""

from .loader import Document

# 复用根目录已实现的切分算法，不重复造轮子
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from chunker import split_by_size, split_by_heading  # noqa: E402

DEFAULT_SIZE = 250
DEFAULT_OVERLAP = 40


def chunk_documents(
    docs: list[Document],
    size: int = DEFAULT_SIZE,
    overlap: int = DEFAULT_OVERLAP,
    by_heading: bool = False,
) -> list[dict]:
    """把每篇 Document 切成块，每块带上 source + meta + 块号。

    返回 list[dict]，每条形如：
      {"text": "...", "source": "risk_register.md", "chunk": 0, "meta": {...}}
    """
    chunks: list[dict] = []
    for doc in docs:
        parts = (
            split_by_heading(doc.text, max_size=size)
            if by_heading
            else split_by_size(doc.text, size=size, overlap=overlap)
        )
        for i, part in enumerate(parts):
            if not part.strip():
                continue
            meta = dict(doc.meta)  # 拷贝，别共享引用
            meta["chunk"] = i
            chunks.append(
                {"text": part, "source": doc.source, "chunk": i, "meta": meta}
            )
    return chunks


if __name__ == "__main__":
    from .loader import load_markdown_dir

    docs = load_markdown_dir(Path(__file__).parent.parent / "sample_docs")
    chunks = chunk_documents(docs)
    print(f"{len(docs)} 篇文档 → {len(chunks)} 块")
    for c in chunks[:3]:
        print(f"  [{c['source']} #{c['chunk']}] {c['text'][:35]}... meta={c['meta']}")
