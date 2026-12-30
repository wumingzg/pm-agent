"""
Day5｜幻觉治理：三道闸，没依据就拒答。
闸1 检索置信度阈值 → 闸2 引用校验 → 闸3 强约束 Prompt。
对 10 个问题（含知识库外的）跑三闸，观察幻觉率。

阈值不是拍脑袋——用评测集调，找误拒和漏放的平衡点。
"""

from llm_client import chat, print_header
from rag_core import build_store
from citation import retrieve_with_source, validate_citations, build_context

CONFIDENCE_THRESHOLD = 0.20  # 评测集调出的平衡点（见脚本末尾阈值扫描）

print_header("hallucination_guard.py —— 幻觉治理三道闸")

store, chunks, metas = build_store()

# 10 个问题：7 个库内可答，3 个库外应拒答
TEST_CASES = [
    ("外部接口联调延迟了几天？", True),
    ("新交付日是哪天？", True),
    ("接口开发进度到多少了？", True),
    ("有哪些高风险项？", True),
    ("风险台账里谁负责什么？", True),
    ("项目定义了哪些核心场景？", True),
    ("Chunk 是怎么分块的？", True),
    ("公司年假有几天？", False),
    ("差旅报销标准是多少？", False),
    ("竞争对手产品定价多少？", False),
]


def guard(question: str) -> dict:
    """三道闸依次过滤，返回决策和回答。"""
    hits = retrieve_with_source(question, top_k=3)
    top_score = hits[0]["score"] if hits else 0.0

    # 闸1：检索置信度阈值
    if top_score < CONFIDENCE_THRESHOLD:
        return {
            "question": question,
            "gate": "闸1-置信度",
            "top_score": top_score,
            "decision": "拒答",
            "answer": (
                f"资料中未找到关于「{question.rstrip('？?')}」的信息。"
                "建议补充相关文档或转人工确认。当前知识库主要覆盖项目管理类文档。"
            ),
        }

    # 闸3：强约束 Prompt（闸2引用校验在生成后做）
    context = build_context(hits)
    prompt = (
        "只根据以下资料回答问题。如果资料不足以回答，必须说'资料未提及'，"
        "禁止使用资料之外的知识，禁止推测，禁止编造。每个结论标注来源片段编号。\n\n"
        f"{context}\n\n问题：{question}"
    )
    answer = chat([{"role": "user", "content": prompt}])["content"]

    # 闸2：引用校验（这里 Mock 无引用，但真实模型若标错可抓）
    check = validate_citations(answer, hits)

    return {
        "question": question,
        "gate": "通过三闸" if check["valid_count"] > 0 or not check["invalid"] else "闸2-引用存疑",
        "top_score": top_score,
        "decision": "回答",
        "answer": answer,
    }


print(f"置信度阈值: {CONFIDENCE_THRESHOLD}\n")
results = []
for q, should_answer in TEST_CASES:
    r = guard(q)
    r["should_answer"] = should_answer
    results.append(r)
    correct = (r["decision"] == "回答") == should_answer
    mark = "✅" if correct else "❌"
    print(f"{mark} {q}")
    print(f"   最高相似度 {r['top_score']:.3f} | 过闸: {r['gate']} | 决策: {r['decision']}")
    print(f"   回答: {r['answer'][:75]}...\n")

# 统计
correct_count = sum(1 for r in results if (r["decision"] == "回答") == r["should_answer"])
out_of_kb = [r for r in results if not r["should_answer"]]
refused = sum(1 for r in out_of_kb if r["decision"] == "拒答")
false_refuse = sum(1 for r in results if r["should_answer"] and r["decision"] == "拒答")

print("=" * 66)
print(f"总体正确率: {correct_count}/{len(results)} = {correct_count/len(results):.0%}")
print(f"库外问题正确拒答率: {refused}/{len(out_of_kb)} = {refused/len(out_of_kb):.0%}")
print(f"误拒率（库内本该答却被拒）: {false_refuse}/{sum(1 for r in results if r['should_answer'])}")
print(f"幻觉率（库外没被拒）: {(len(out_of_kb)-refused)}/{len(out_of_kb)}")
# ---------- 阈值扫描：用数字摆出"误拒 vs 漏放"的权衡 ----------
print("\n" + "=" * 66)
print("【阈值扫描】用同一批 case 扫不同阈值，找最佳平衡点：")
print(f"  {'阈值':<6} {'总体正确':<10} {'误拒(库内)':<12} {'漏放(库外/幻觉)':<16}")
for t in (0.15, 0.18, 0.20, 0.22, 0.25):
    old = CONFIDENCE_THRESHOLD
    globals()["CONFIDENCE_THRESHOLD"] = t  # 模块级变量，guard() 会读取
    rs = [(guard(q), should) for q, should in TEST_CASES]
    correct = sum(1 for r, should in rs if (r["decision"] == "回答") == should)
    false_ref = sum(1 for r, should in rs if should and r["decision"] == "拒答")
    leak = sum(1 for r, should in rs if not should and r["decision"] == "回答")
    globals()["CONFIDENCE_THRESHOLD"] = old
    mark = " ← 当前" if abs(t - old) < 1e-9 else ""
    print(f"  {t:<6} {correct}/10{'':<5} {false_ref}/7{'':<7} {leak}/3{mark}")

print("\n  · 调低 → 误拒减少，但库外问题漏放（幻觉上升）")
print("  · 调高 → 幻觉减少，但库内问题被误拒")
print("  → 0.20 是本批 case 的最佳平衡点。这就是阈值调优的核心权衡，")
print("    必须用固定评测集扫出来，不能拍脑袋定。")
