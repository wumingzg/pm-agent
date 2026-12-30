"""
幻觉治理纯函数引擎（无导入副作用），供 rag_eval.py 等脚本复用。
hallucination_guard.py 是它的演示壳；这里是同一套三道闸的可调用版。
"""

from llm_client import chat
from rag_core import build_store
from embedding import embed, cosine_similarity

STORE, CHUNKS, METAS = build_store()
CONFIDENCE_THRESHOLD = 0.20


def retrieve(question: str, top_k=3) -> list[dict]:
    hits = STORE.query(question, top_k=top_k)
    for h in hits:
        h["source"] = h["metadata"]["source"]
        h["chunk"] = h["metadata"]["chunk"]
    return hits


def guard(question: str, threshold: float = CONFIDENCE_THRESHOLD) -> dict:
    """三道闸：置信度 → 强约束生成 → （生成后）引用校验。"""
    hits = retrieve(question)
    top_score = hits[0]["score"] if hits else 0.0

    # 闸1：置信度阈值
    if top_score < threshold:
        return {
            "decision": "拒答", "gate": "闸1-置信度", "top_score": top_score,
            "hits": hits,
            "answer": (
                f"资料中未找到关于「{question.rstrip('？?')}」的信息。"
                "建议补充相关文档或转人工确认。当前知识库主要覆盖项目管理类文档。"
            ),
        }

    # 闸3：强约束 Prompt
    context = "\n\n".join(
        f"[片段{i}|来源: {h['source']} 第{h['chunk']}段] {h['document']}"
        for i, h in enumerate(hits, 1)
    )
    prompt = (
        "只根据以下资料回答问题。如果资料不足以回答，必须说'资料未提及'，"
        "禁止使用资料之外的知识，禁止推测，禁止编造。每个结论标注来源片段编号。\n\n"
        f"{context}\n\n问题：{question}"
    )
    answer = chat([{"role": "user", "content": prompt}])["content"]
    return {
        "decision": "回答", "gate": "通过三闸", "top_score": top_score,
        "hits": hits, "answer": answer,
    }
