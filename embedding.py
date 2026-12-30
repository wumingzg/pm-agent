"""
轻量向量化：字符 n-gram + TF-IDF + 哈希降维。
接口和真实 Embedding 模型一致（embed(texts) -> 向量矩阵），
以后换 sentence-transformers / OpenAI embeddings 只改这个文件。

Java 对照：相当于一个文本特征抽取器，把 String[] 转成 double[][]。
"""

import re
import numpy as np

DEFAULT_DIM = 256  # 维度太小哈希冲突会让无关文本虚高，256 是效果/速度的平衡点
NGRAM = 2


def _ngrams(text: str, n: int = NGRAM) -> list[str]:
    """切字符 n-gram：'项目延期' -> ['项目','目延','延期']。"""
    text = re.sub(r"\s+", "", text)  # 去空白，避免空格 dominate
    if len(text) < n:
        return [text] if text else []
    return [text[i : i + n] for i in range(len(text) - n + 1)]


def _idf(all_tokens: list[list[str]]) -> dict[str, float]:
    """计算全局 IDF：越罕见的 n-gram 区分度越高。"""
    import math

    doc_count = len(all_tokens)
    df: dict[str, int] = {}
    for tokens in all_tokens:
        for t in set(tokens):
            df[t] = df.get(t, 0) + 1
    return {
        t: math.log((doc_count + 1) / (c + 1)) + 1.0  # 平滑 IDF
        for t, c in df.items()
    }


def _hash_slot(token: str, dim: int) -> int:
    """把 token 稳定哈希到 [0, dim) 的槽位（同一 token 永远同一槽）。"""
    h = 0
    for ch in token:
        h = (h * 31 + ord(ch)) & 0xFFFFFFFF
    return h % dim


def embed(texts: list[str], dim: int = DEFAULT_DIM) -> np.ndarray:
    """
    把文本列表变成向量矩阵，shape = (len(texts), dim)。
    和真实 Embedding 模型接口一致：embed(["a","b"]) -> [[...],[...]]
    """
    token_lists = [_ngrams(t) for t in texts]
    idf = _idf(token_lists)

    vectors = np.zeros((len(texts), dim), dtype=np.float32)
    for i, tokens in enumerate(token_lists):
        if not tokens:
            continue
        # TF：当前文本里的词频
        tf: dict[str, int] = {}
        for t in tokens:
            tf[t] = tf.get(t, 0) + 1
        # TF × IDF 累加到哈希槽位（哈希冲突时相加，可接受）
        for token, count in tf.items():
            vectors[i, _hash_slot(token, dim)] += count * idf.get(token, 1.0)
        # L2 归一化：让向量只剩"方向"，方便算余弦
        norm = np.linalg.norm(vectors[i])
        if norm > 0:
            vectors[i] /= norm
    return vectors


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """余弦相似度：-1~1，越大越相近。向量已归一化时就是点积。"""
    na, nb = np.linalg.norm(a), np.linalg.norm(b)
    if na == 0 or nb == 0:
        return 0.0
    return float(np.dot(a, b) / (na * nb))


def top_k(query: str, texts: list[str], k: int = 3, dim: int = DEFAULT_DIM):
    """便捷函数：给一个问题和文本列表，返回 [(索引, 文本, 分数)] Top-K。"""
    if not texts:
        return []
    q_vec = embed([query], dim)[0]
    doc_vecs = embed(texts, dim)
    scores = [cosine_similarity(q_vec, v) for v in doc_vecs]
    order = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:k]
    return [(i, texts[i], scores[i]) for i in order]


if __name__ == "__main__":
    print("=" * 60)
    print("embedding.py 自检 —— 字符 n-gram + TF-IDF")
    print("=" * 60)

    texts = [
        "项目延期风险",
        "进度有延迟风险",
        "今天天气不错",
        "接口联调延迟三天",
        "客户沟通话术",
    ]
    vecs = embed(texts)
    print(f"\n【1. 向量化】{len(texts)} 段文本 -> {vecs.shape} 矩阵")
    print("   '项目延期风险' 前8维:", np.round(vecs[0][:8], 3).tolist())

    print("\n【2. 相似度矩阵】以 '项目延期风险' 为参照：")
    for i in range(1, len(texts)):
        print(f"   {texts[i]:<16} cos = {cosine_similarity(vecs[0], vecs[i]):.3f}")

    print("\n【3. 检索演示】问题：'接口联调延迟'")
    for idx, text, score in top_k("接口联调延迟", texts, k=3):
        print(f"   [{idx}] {text:<16} {score:.3f}")

    print("\n【局限观察】问 '进度延迟'（和'项目延期'字面不同）：")
    for idx, text, score in top_k("进度延迟", texts, k=3):
        print(f"   [{idx}] {text:<16} {score:.3f}")
    print("\n→ 字符 n-gram 靠字面重叠，'延期'和'延迟'字面不像就匹配不到。")
    print("  这个局限第6周调优时正好当教材。")
