"""
手写迷你 RAG：切分 -> 向量化 -> 检索 -> 拼 Prompt -> 调 LLM。
全链路 100 行左右，每一步都能单独改、单独看——这是本周核心产出。

Java 对照：
  build_index ≈ 初始化 DAO 数据
  retrieve    ≈ 带相似度排序的 query
  answer      ≈ 业务服务入口（编排上面两步 + 外部调用）
"""

from embedding import embed, cosine_similarity
from chunker import split_by_size
from llm_client import chat, print_header

CHUNK_SIZE = 300
OVERLAP = 50
TOP_K = 3

# 示例项目文档：真实场景换成你的周报/需求文档
DEMO_DOC = """项目周报（第 12 周）
本周完成需求评审与接口设计，接口开发进度 80%。

风险台账
高风险：外部接口联调延迟 3 天，位于关键路径，可能拖累整体交付 2 周。
中风险：客户尚未知情，预期存在落差，需 24 小时内书面同步。
已关闭风险：测试环境资源不足问题，上周已扩容解决。

会议纪要（12月8日）
会议决定：里程碑延后一周，新交付日 12 月 20 日。
行动项：张三负责接口联调，李四负责客户沟通，王五准备集成测试用例。

下周计划
完成接口开发，启动集成测试，每周三书面同步客户进展。

技术架构说明
文档解析后按 300 字分块，重叠 50 字，用字符 n-gram 加 TF-IDF 向量化，检索 Top-3 片段拼进 Prompt。

质量管理
本周发现 5 个缺陷，其中 1 个阻断级已修复。代码评审覆盖率达到 85%。

（注：本文档未涉及公司考勤、年假、薪酬等人事制度）"""


def build_index(doc_text: str, size: int = CHUNK_SIZE, overlap: int = OVERLAP):
    """离线建库：切块 + 向量化。返回 (chunks, vectors)。"""
    chunks = split_by_size(doc_text, size=size, overlap=overlap)
    vectors = embed(chunks)
    return chunks, vectors


def retrieve(question: str, chunks: list[str], vectors, top_k: int = TOP_K):
    """在线检索：问题向量和所有块向量算余弦，取 Top-K。"""
    q_vec = embed([question])[0]
    scores = [cosine_similarity(q_vec, v) for v in vectors]
    top_idx = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:top_k]
    return [(chunks[i], scores[i]) for i in top_idx]


def answer(question: str, chunks: list[str], vectors) -> dict:
    """生成：检索片段拼进带引用约束的 Prompt，调模型。"""
    hits = retrieve(question, chunks, vectors)
    context = "\n\n".join(
        f"[片段{i+1}] {c}" for i, (c, s) in enumerate(hits)
    )
    prompt = (
        "只根据以下资料回答问题，回答末尾标注引用的片段编号。"
        "如果资料中没有答案，明确说'资料未提及'，不要编造。\n\n"
        f"{context}\n\n问题：{question}"
    )
    result = chat([{"role": "user", "content": prompt}])
    result["hits"] = hits
    return result


if __name__ == "__main__":
    print_header("mini_rag.py —— 手写 RAG 全链路")

    print("\n【离线建库】一次性：切块 + 向量化")
    chunks, vectors = build_index(DEMO_DOC)
    print(f"  文档切成 {len(chunks)} 块，每块向量化完成，shape={vectors.shape}")
    for i, c in enumerate(chunks):
        print(f"    块{i+1}({len(c)}字): {c[:30].replace(chr(10),' ')}...")

    questions = [
        "外部接口联调延迟了几天？",   # 能答：文档明确写了
        "目前有哪些风险？",           # 答不全：风险分散在几块
        "公司年假有几天？",           # 答不了：文档根本没有 -> 看会不会编
    ]

    for q in questions:
        print("\n" + "-" * 60)
        print(f"【提问】{q}")
        r = answer(q, chunks, vectors)
        print("【检索到的片段】")
        for i, (c, s) in enumerate(r["hits"]):
            print(f"  片段{i+1}(相似度{s:.3f}): {c[:45].replace(chr(10),' ')}...")
        print(f"【回答 · {r['mode']}模式】\n  {r['content']}")

    print("\n" + "=" * 60)
    print("观察重点：第3个问题文档里没有答案，看模型是说'资料未提及'还是瞎编。")
    print("→ 这就是 RAG 幻觉治理的起点，第6周会强化拒答 + 引用校验。")
