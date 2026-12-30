"""
Day3｜Query 改写 + 上下文拼接：
① 多轮追问指代消解  ② 关键词扩展  ③ 拼写纠错
④ Lost in the Middle 实验  ⑤ 上下文去重

用 llm_client 的双模式：无密钥 Mock 也能跑通全流程。
"""

from llm_client import chat, print_header
from rag_core import build_store

print_header("query_rewrite.py —— Query 改写 + 上下文拼接")

history = [
    {"role": "user", "content": "项目目前有哪些风险？"},
    {"role": "assistant", "content": "识别到接口联调延迟（高）和客户预期落差（中）两个风险。"},
]


# ---------- ① 多轮追问改写：指代消解 ----------
def rewrite_followup(history: list[dict], question: str) -> str:
    """把'它/那个'这类指代，改写成能独立检索的问题。"""
    prompt = (
        "把下面的追问改写成独立问题，补全指代词（它/那个/这个），只输出改写后的问题。\n\n"
        + "对话历史：\n"
        + "\n".join(f"{m['role']}: {m['content']}" for m in history)
        + f"\n追问：{question}\n改写："
    )
    r = chat([{"role": "user", "content": prompt}])
    return r["content"].strip()


print("\n【1. 多轮追问改写（指代消解）】")
for followup in ["它影响交付吗？", "那谁负责呢？"]:
    rewritten = rewrite_followup(history, followup)
    print(f"  追问: {followup}")
    print(f"  改写: {rewritten[:90]}")


# ---------- ② 关键词扩展 ----------
def expand_query(question: str) -> str:
    """给含糊问题补充同义/相关词，提升召回。"""
    expansions = {
        "进度": "进度 完成情况 里程碑 状态",
        "风险": "风险 阻塞 问题 隐患",
        "负责": "负责 负责人 责任人 owner",
    }
    result = question
    for k, v in expansions.items():
        if k in question:
            result += " " + v
    return result


print("\n【2. 关键词扩展】")
for q in ["进度怎么样？", "谁负责这块？"]:
    print(f"  原问: {q}")
    print(f"  扩展: {expand_query(q)}")


# ---------- ③ 拼写纠错 ----------
TYPO_DICT = {"Chuck": "Chunk", "chuck": "Chunk", "RAG检索": "RAG 检索"}


def correct_typos(question: str) -> tuple[str, list[str]]:
    fixed = question
    corrections = []
    for wrong, right in TYPO_DICT.items():
        if wrong in fixed:
            fixed = fixed.replace(wrong, right)
            corrections.append(f"{wrong}→{right}")
    return fixed, corrections


print("\n【3. 拼写纠错】")
q = "Chuck 切分用的多大？"
fixed, corrections = correct_typos(q)
print(f"  原问: {q}")
print(f"  纠正: {fixed}  ({', '.join(corrections)})")
print("  → 上周这个 case 就是拼错字导致检索不到，改写阶段加一道词典就能救回")


# ---------- ④ Lost in the Middle 实验 ----------
print("\n【4. Lost in the Middle：相关片段放中间 vs 放首尾】")
store, chunks, metas = build_store()

# 模拟：最相关片段 + 4 个干扰片段
relevant = chunks[6]  # 假设这是最相关的
noise = [chunks[i] for i in (0, 1, 2, 3)]
question = "技术方案里 Chunk 是怎么切分的？"

# 布局A：最相关埋在中间
middle_order = noise[:2] + [f"[相关]{relevant}"] + noise[2:]
# 布局B：最相关放首尾
edge_order = [f"[相关]{relevant}"] + noise + [f"[相关]{relevant}"]

for label, order in [("中间布局", middle_order), ("首尾布局", edge_order)]:
    ctx = "\n".join(f"[片段{i+1}] {c}" for i, c in enumerate(order))
    prompt = (
        "只根据以下资料回答问题，标注引用的片段编号。"
        f"\n\n{ctx}\n\n问题：{question}"
    )
    # 注：必须带"只根据以下资料回答"才能让 Mock 走 RAG 分支（真实模型无此限制）
    r = chat([{"role": "user", "content": prompt}])
    print(f"  [{label}] {r['content'][:100]}")

print("  → 真实模型下，首尾布局对中间信息的利用率更高；")
print("    Mock 下差异不明显，但拼接策略的工程价值是真的（第6周笔记有论文依据）")


# ---------- ⑤ 上下文去重 ----------
print("\n【5. 上下文去重：重叠块只留一份】")


def dedup_context(chunks: list[str], threshold=0.8) -> tuple[list[str], int]:
    """简单去重：两块的二元切分集合 Jaccard 超过阈值就去掉后一个。"""
    def bigrams(t):
        t = t.replace("\n", "").replace(" ", "")
        return set(t[i:i+2] for i in range(len(t) - 1))

    keep = []
    removed = 0
    for c in chunks:
        bg = bigrams(c)
        dup = False
        for k in keep:
            kb = bigrams(k)
            union = bg | kb
            if union and len(bg & kb) / len(union) >= threshold:
                dup = True
                break
        if dup:
            removed += 1
        else:
            keep.append(c)
    return keep, removed


# 造两个高度重叠的块演示（重叠切分产生的相邻块，绝大部分内容相同）
c1 = "接口开发完成80%，预计下周完成。风险是接口联调延迟3天，客户尚未知情，需24小时内同步。"
c2 = "接口开发完成80%，预计下周完成。风险是接口联调延迟3天，客户尚未知情，需24小时内同步。"
kept, removed = dedup_context([c1, c2, chunks[0]])
print(f"  输入 3 块 → 去重后 {len(kept)} 块，去掉 {removed} 块")
print(f"  被去掉的是重叠切分产生的重复块（内容完全相同的相邻块）")
print("  → 省 token、减少重复信息干扰，长上下文场景尤其重要")

print("\n" + "=" * 66)
print("本日五招：指代消解 / 关键词扩展 / 拼写纠错 / 上下文布局 / 去重")
print("它们是检索之后、生成之前的'中间层'，FDE 现场调效果时最先动的就是这一层。")
