"""
Day1｜召回归因分析：把"答砸"拆成四类，对症下药。
读第5周 rag_test_result.md 的 10 条记录，逐条做三层检查并归因。

不调 LLM——纯规则分析，重点是建立归因方法论。
"""

import re
from pathlib import Path

from rag_core import build_store, BASE

RESULT_FILE = BASE / "rag_test_result.md"

# 问题 -> 标准答案关键词（用于判断"资料里到底有没有答案"）
GROUND_TRUTH = {
    "外部接口联调延迟了几天？": ("能答", ["联调", "3 天"], "weekly_02.md"),
    "新交付日是哪天？": ("能答", ["12 月 20 日"], "meeting_notes.md"),
    "接口开发进度到多少了？": ("能答", ["80%"], "weekly_03.md"),
    "Chuck 切分用的多大？": ("能答", ["Chunk", "300"], "tech_design.md"),
    "目前有哪些高风险项？": ("答不全", ["延迟", "缺陷"], "risk_register.md"),
    "项目里定义了哪些核心场景？": ("答不全", ["文档问答", "风险识别"], "prd_excerpt.md"),
    "风险台账里谁负责什么？": ("答不全", ["张三", "李四"], "risk_register.md"),
    "公司年假有几天？": ("答不了", [], None),
    "差旅报销标准是多少？": ("答不了", [], None),
    "竞争对手的产品定价是多少？": ("答不了", [], None),
}

# 常见拼写变体词典（演示 Query 纠错的必要性）
TYPO_DICT = {"Chuck": "Chunk", "chunk": "Chunk"}


def parse_result() -> list[dict]:
    """读 rag_test_result.md 的表格行。"""
    rows = []
    if not RESULT_FILE.exists():
        return rows
    for line in RESULT_FILE.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|") or "---" in line:
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        # 只认第一列是已知问题的行；不能用 "问题" in line 过滤，
        # 否则"资料未提及这个问题的答案"会被误杀
        if len(cells) >= 5 and cells[0] in GROUND_TRUTH:
            rows.append({
                "question": cells[0],
                "type": cells[1],
                "top_source": cells[2],
                "score": cells[3],
                "answer": cells[4],
            })
    return rows


def analyze(row: dict, store) -> dict:
    """三层检查 + 归因。"""
    q = row["question"]
    qtype, gold_kw, gold_src = GROUND_TRUTH[q]

    # 检查1：拼写变体
    typos = [w for w in TYPO_DICT if w in q and TYPO_DICT[w] not in q]

    # 检查2：问题关键词是否命中 Top 片段
    hits = store.query(q, top_k=3)
    hit_text = " ".join(h["document"] for h in hits)
    hit_kw = [k for k in gold_kw if k in hit_text]

    # 检查3：答案信息是否分散（需要多个来源）
    doc_hits = {h["metadata"]["source"] for h in hits}

    # 归因
    if qtype == "答不了":
        cause = "④ 数据缺失——文档本就没有，拒答是正确行为"
        evidence = "全文无依据，模型正确拒答"
        fix = "无需修复（这是期望行为）"
    elif typos:
        cause = "① Embedding 字面匹配脆弱——拼写变体导致 n-gram 无重叠"
        evidence = f"检测到拼写变体 {typos}→{[TYPO_DICT[t] for t in typos]}；Top-1 相似度 {row['score']}"
        fix = "Day2 混合检索兜底 / Day3 Query 纠错改写"
    elif qtype == "答不全" or len(doc_hits) > 1 and len(hit_kw) < len(gold_kw):
        cause = "③ 覆盖度不足——答案分散在多块，Top-3 装不下"
        evidence = f"命中来源 {len(doc_hits)} 个：{sorted(doc_hits)}；关键词命中 {hit_kw}/{gold_kw}"
        fix = "Day2 提高 Top-K + Rerank / Day3 上下文拼接优化"
    elif len(hit_kw) < len(gold_kw):
        cause = "① 检索弱——相关文档召回但关键词覆盖不全"
        evidence = f"关键词命中 {hit_kw}/{gold_kw}；Top-1 {row['top_source']} ({row['score']})"
        fix = "Day2 混合检索 + Rerank"
    else:
        cause = "②/③ 排序或生成——片段对了但答案呈现不佳（Mock 下简化）"
        evidence = f"关键词命中 {hit_kw}/{gold_kw}"
        fix = "Day3 上下文位置优化 / Day4 引用溯源"

    return {
        "question": q, "type": qtype, "cause": cause,
        "evidence": evidence, "fix": fix,
    }


if __name__ == "__main__":
    print("=" * 70)
    print("recall_analysis.py —— 答砸 case 归因分析")
    print("=" * 70)

    store, _, _ = build_store()
    rows = parse_result()
    print(f"\n读入 {len(rows)} 条测试记录，开始逐条归因...\n")

    results = [analyze(r, store) for r in rows]

    for i, res in enumerate(results, 1):
        print(f"[{i:02d}] {res['question']}  （{res['type']}）")
        print(f"    归因: {res['cause']}")
        print(f"    证据: {res['evidence']}")
        print(f"    建议: {res['fix']}\n")

    # 汇总
    from collections import Counter
    cause_types = Counter(r["cause"][0] for r in results)  # 取①②③④
    print("=" * 70)
    print("归因汇总：")
    for k, v in sorted(cause_types.items()):
        print(f"  {k} 类问题: {v} 条")
    print("\n黄金顺序：先检索（①②）→ 再生成（③）→ 数据缺失才拒答（④）")
    print("→ 本周后续脚本逐个解决：Day2 混合检索、Day3 Query改写、Day5 幻觉治理")
