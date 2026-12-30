"""
纯 Python 向量库：存向量 + 元数据过滤 + 余弦相似度 Top-K + JSON 持久化。
原理和 chromadb 的 Collection 一致，只是没做工程优化（无索引加速）。

Java 对照：一个内存 DAO
  add()    ≈ insert
  query()  ≈ 带 where 和相似度排序的 select
  save()/load() ≈ 序列化 / 反序列化
"""

import json
from pathlib import Path

import numpy as np

from embedding import embed, cosine_similarity, DEFAULT_DIM


class VectorStore:
    """极简向量库。数据存在内存，可持久化到 JSON。"""

    def __init__(self, dim: int = DEFAULT_DIM):
        self.dim = dim
        self.documents: list[str] = []
        self.metadatas: list[dict] = []
        self.vectors: list[np.ndarray] = []

    def add(
        self,
        documents: list[str],
        vectors: np.ndarray,
        metadatas: list[dict] | None = None,
    ) -> None:
        """添加文档及其向量。metadatas 用于过滤，如 {'source': 'weekly'}。"""
        if metadatas is None:
            metadatas = [{} for _ in documents]
        assert len(documents) == len(vectors) == len(metadatas), "三者长度必须一致"
        self.documents.extend(documents)
        self.metadatas.extend(metadatas)
        self.vectors.extend([np.asarray(v) for v in vectors])

    def query(
        self,
        question: str,
        top_k: int = 3,
        where: dict | None = None,
    ) -> list[dict]:
        """
        检索：先按 where 过滤元数据，再算余弦相似度取 Top-K。
        where={'source':'weekly'} 只查周报——企业文档隔离就这么实现。
        """
        candidates = [
            i for i, meta in enumerate(self.metadatas)
            if not where or all(meta.get(k) == v for k, v in where.items())
        ]
        if not candidates:
            return []

        q_vec = embed([question], self.dim)[0]
        scored = [
            (i, self.documents[i], cosine_similarity(q_vec, self.vectors[i]))
            for i in candidates
        ]
        scored.sort(key=lambda x: x[2], reverse=True)
        return [
            {
                "id": i,
                "document": doc,
                "metadata": self.metadatas[i],
                "score": round(score, 4),
            }
            for i, doc, score in scored[:top_k]
        ]

    def save(self, path: str = "vectors.json") -> None:
        """持久化到 JSON：向量转 list，加载时再转回 numpy。"""
        data = {
            "dim": self.dim,
            "documents": self.documents,
            "metadatas": self.metadatas,
            "vectors": [v.tolist() for v in self.vectors],
        }
        Path(path).write_text(
            json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def load(self, path: str = "vectors.json") -> None:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        self.dim = data["dim"]
        self.documents = data["documents"]
        self.metadatas = data["metadatas"]
        self.vectors = [np.asarray(v) for v in data["vectors"]]

    def __len__(self) -> int:
        return len(self.documents)


if __name__ == "__main__":
    print("=" * 60)
    print("vector_store.py 自检 —— 手写向量库")
    print("=" * 60)

    # 1) 建库：两类文档，打上不同 source 标签
    docs = [
        "项目周报：接口开发完成80%，存在2个阻塞项，依赖外部联调。",
        "周报补充：下周启动集成测试，每周三同步客户。",
        "风险台账：高风险-接口联调延迟3天，位于关键路径。",
        "风险台账：中风险-客户预期落差，需24小时内同步。",
        "会议纪要：决定里程碑延后一周，新交付日12月20日。",
    ]
    sources = ["weekly", "weekly", "risk", "risk", "meeting"]
    metas = [{"source": s, "idx": i} for i, s in enumerate(sources)]

    store = VectorStore()
    store.add(docs, embed(docs), metas)
    print(f"\n【1. 建库】存入 {len(store)} 条文档")

    # 2) 全库检索
    print("\n【2. 全库检索】问题：'接口联调延迟'")
    for i, hit in enumerate(store.query("接口联调延迟", top_k=3)):
        print(f"   {i+1}. [{hit['score']:.3f}] {hit['document'][:38]}... (source={hit['metadata']['source']})")

    # 3) 带 where 过滤
    print("\n【3. 过滤检索】同样的问题，但限定 source='risk'")
    for i, hit in enumerate(store.query("接口联调延迟", top_k=3, where={"source": "risk"})):
        print(f"   {i+1}. [{hit['score']:.3f}] {hit['document'][:38]}... (source={hit['metadata']['source']})")
    print("   → 只返回风险台账的文档，这就是企业文档隔离的原理")

    # 4) 持久化 + 重新加载
    print("\n【4. 持久化】")
    store.save("vectors_demo.json")
    reloaded = VectorStore()
    reloaded.load("vectors_demo.json")
    print(f"   存盘后重新加载：{len(reloaded)} 条，检索正常")
    r = reloaded.query("联调延迟")
    print(f"   验证检索：{r[0]['document'][:30]}... [{r[0]['score']:.3f}]")
    Path("vectors_demo.json").unlink(missing_ok=True)  # 清理测试文件
    print("   （测试文件 vectors_demo.json 已清理）")

    print("\n【和 chromadb 对照】")
    print("   store.add()  ≈ collection.add(documents, embeddings, metadatas, ids)")
    print("   store.query()≈ collection.query(query_embeddings, n_results, where)")
    print("   store.save() ≈ chromadb 的 persist（自动持久化）")
