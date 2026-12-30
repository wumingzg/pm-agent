"""
Day2｜混合检索：BM25 关键词 + 向量语义，RRF 融合 + Rerank 精排。
两路召回互补，粗排求快、精排求准——生产 RAG 的标准架构。

不装任何新包：BM25 和 RRF 都手写。中文用二元切分代替真分词。
"""

import math
import re
from collections import Counter

from embedding import embed, cosine_similarity
from rag_core import build_store
from llm_client import print_header

ALPHA = 0.5  # 向量权重：1.0纯向量 / 0.0纯BM25 / 0.5均衡
RRF_K = 60   # RRF 常数，通常取 60


def bigrams(text: str) -> list[str]:
    """中文二元切分（简易分词）：'接口联调' -> ['接口','口联','联调']。"""
    text = re.sub(r"\s+", "", text)
    return [text[i:i+2] for i in range(len(text) - 1)] or ([text] if text else [])


class BM25:
    """手写 BM25：词频饱和 + 长度归一化，比朴素 TF-IDF 强。"""

    def __init__(self, docs: list[str], k1=1.5, b=0.75):
        self.k1, self.b = k1, b
        self.docs = docs
        self.tokens = [bigrams(d) for d in docs]
        self.avgdl = sum(len(t) for t in self.tokens) / max(len(self.tokens), 1)
        self.df: Counter = Counter()
        for toks in self.tokens:
            self.df.update(set(toks))
        n = len(docs)
        self.idf = {
            t: math.log(1 + (n - c + 0.5) / (c + 0.5))
            for t, c in self.df.items()
        }

    def score(self, query: str) -> list[float]:
        q_tokens = bigrams(query)
        scores = []
        for toks in self.tokens:
            tf = Counter(toks)
            dl = len(toks)
            s = 0.0
            for t in q_tokens:
                if t not in tf:
                    continue
                freq = tf[t]
                denom = freq + self.k1 * (1 - self.b + self.b * dl / self.avgdl)
                s += self.idf.get(t, 0) * freq * (self.k1 + 1) / denom
            scores.append(s)
        return scores


def vector_scores(query: str, chunks: list[str]) -> list[float]:
    q_vec = embed([query])[0]
    doc_vecs = embed(chunks)
    return [cosine_similarity(q_vec, v) for v in doc_vecs]


def topk_indices(scores: list[float], k: int) -> list[int]:
    return sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:k]


def rrf_fusion(vec_rank: list[int], bm25_rank: list[int], k=RRF_K) -> dict[int, float]:
    """RRF：只看排名不看分数，天然融合两种尺度不同的检索器。"""
    fused: dict[int, float] = {}
    for rank_list in (vec_rank, bm25_rank):
        for rank, idx in enumerate(rank_list, start=1):
            fused[idx] = fused.get(idx, 0.0) + 1.0 / (k + rank)
    return fused


def rerank(query: str, candidates: list[int], chunks: list[str],
           rrf: dict[int, float], vec_s: list[float], bm25_s: list[float]) -> list[tuple[int, float]]:
    """
    精排：综合 RRF 排名分 + 关键词覆盖 + 相似度 + 长度适中度。
    生产环境这里换成 Cross-Encoder 模型，接口不变。
    """
    q_tokens = set(bigrams(query))
    # RRF 原始分数很小（约 0.03），按候选里的最大值归一化到 [0,1] 才有区分度
    max_rrf = max((rrf.get(i, 0) for i in candidates), default=1e-9) or 1e-9
    results = []
    for idx in candidates:
        text_tokens = set(bigrams(chunks[idx]))
        coverage = len(q_tokens & text_tokens) / max(len(q_tokens), 1)
        length_fit = 1.0 if 40 <= len(chunks[idx]) <= 400 else 0.6
        rrf_norm = rrf.get(idx, 0) / max_rrf  # 归一化：排名越靠前越接近 1
        final = (
            0.60 * rrf_norm                             # 排名融合分（主信号）
            + 0.15 * coverage                           # 关键词覆盖
            + 0.15 * min(vec_s[idx] / 0.5, 1.0)        # 向量相似度
            + 0.10 * length_fit                         # 长度适中
        )
        results.append((idx, round(final, 4)))
    return sorted(results, key=lambda x: x[1], reverse=True)


def hybrid_search(query: str, chunks: list[str], top_k=3, show_detail=True):
    bm25 = BM25(chunks)
    bm25_s = bm25.score(query)
    vec_s = vector_scores(query, chunks)

    vec_rank = topk_indices(vec_s, 10)
    bm25_rank = topk_indices(bm25_s, 10)

    if show_detail:
        print(f"\n[纯向量 Top-3]")
        for i, idx in enumerate(vec_rank[:3], 1):
            print(f"   {i}. [{vec_s[idx]:.3f}] {chunks[idx][:42].replace(chr(10),' ')}...")
        print(f"\n[纯 BM25 Top-3]")
        for i, idx in enumerate(bm25_rank[:3], 1):
            print(f"   {i}. [{bm25_s[idx]:.3f}] {chunks[idx][:42].replace(chr(10),' ')}...")

    fused = rrf_fusion(vec_rank, bm25_rank)
    candidates = [idx for idx, _ in sorted(fused.items(), key=lambda x: x[1], reverse=True)][:10]
    ranked = rerank(query, candidates, chunks, fused, vec_s, bm25_s)
    return ranked[:top_k]


if __name__ == "__main__":
    print_header("hybrid_search.py —— 混合检索 + Rerank")

    store, chunks, metas = build_store()
    print(f"\n建库：{len(chunks)} 个文档块")

    queries = [
        "Chuck 切分用的多大？",   # 上周拼错字的答砸 case
        "目前有哪些高风险项？",   # 上周覆盖度不足的 case
        "风险台账里谁负责什么？", # 上周另一个答不全 case
    ]
    for q in queries:
        print("\n" + "=" * 66)
        print(f"【问题】{q}")
        results = hybrid_search(q, chunks, top_k=3)
        print(f"\n[混合+Rerank Top-3]")
        for i, (idx, score) in enumerate(results, 1):
            src = metas[idx]["source"]
            print(f"   {i}. [{score:.4f}] {src}: {chunks[idx][:40].replace(chr(10),' ')}...")

    print("\n" + "=" * 66)
    print("【诚实的观察】混合检索不是万能药：")
    print("  · '风险台账谁负责' —— risk_register 在 BM25 榜第1，混合后稳居第一 ✅")
    print("  · '高风险项' —— risk_register 虽在 BM25 榜第1，但向量榜没进前10，")
    print("    RRF 偏向'两路都靠前'的文档，把它挤到第三 ⚠️")
    print("  这是 RRF 的真实局限：一路强、一路弱的文档会被稀释。")
    print("  生产解法：调两路权重（ALPHA）、或提高 BM25 权重、或用学过的 Rerank 模型。")
    print("  调优没有免费午餐——每个改动都有代价，要用评测集验证，不能凭感觉。")
