"""
Day4｜引用溯源：回答标注 [来源: xxx.md 第N段]，让客户点回原文核对。
检索保留 source 元数据 -> 拼接带来源编号 -> 生成强制引用 -> 程序化校验。

四层里最关键的是第四层校验：不能只信模型标的引用。
"""

import re
from llm_client import chat, print_header
from rag_core import build_store

print_header("citation.py —— 引用溯源")

store, chunks, metas = build_store()


# ---------- 第一层：检索保留来源 ----------
def retrieve_with_source(query: str, top_k=3) -> list[dict]:
    """检索结果带 source / chunk 元数据。"""
    hits = store.query(query, top_k=top_k)
    for h in hits:
        h["source"] = h["metadata"]["source"]
        h["chunk"] = h["metadata"]["chunk"]
    return hits


# ---------- 第二层：拼接带来源编号的片段 ----------
def build_context(hits: list[dict]) -> str:
    lines = []
    for i, h in enumerate(hits, 1):
        lines.append(
            f"[片段{i}|来源: {h['source']} 第{h['chunk']}段] {h['document']}"
        )
    return "\n\n".join(lines)


# ---------- 第三层：生成强制引用 ----------
def generate(query: str, hits: list[dict]) -> str:
    context = build_context(hits)
    prompt = (
        "只根据以下资料回答问题。每个结论后面必须标注 [来源: 文件名 第N段]。"
        "资料没有就说'资料未提及'，不要编造。\n\n"
        f"{context}\n\n问题：{query}"
    )
    return chat([{"role": "user", "content": prompt}])["content"]


# ---------- 第四层：程序化校验引用 ----------
def validate_citations(answer: str, hits: list[dict]) -> dict:
    """
    校验回答里的 [来源: xxx 第N段] 是否真实存在于检索片段中。
    抓出编造/错误的出处——这是引用溯源的核心价值。
    """
    cited = re.findall(r"\[来源:\s*([^\]]+)\]", answer)
    valid_sources = {h["source"] for h in hits}
    valid_pairs = {(h["source"], h["chunk"]) for h in hits}

    results = []
    for c in cited:
        src = c.strip()
        # 提取文件名和段号
        name_match = re.match(r"([^\s]+)\.md", src)
        chunk_match = re.search(r"第(\d+)段", src)
        name = name_match.group(1) + ".md" if name_match else None
        chunk = int(chunk_match.group(1)) if chunk_match else None
        ok = (name in valid_sources) and ((name, chunk) in valid_pairs if chunk is not None else True)
        results.append({"cite": c, "valid": ok})

    return {
        "cited_count": len(cited),
        "valid_count": sum(1 for r in results if r["valid"]),
        "invalid": [r["cite"] for r in results if not r["valid"]],
        "has_citation": len(cited) > 0,
    }


if __name__ == "__main__":
    queries = [
        "外部接口联调延迟了几天？",   # 能答：应带真实引用
        "公司年假有几天？",           # 答不了：应拒答、无引用
    ]

    for q in queries:
        print("\n" + "=" * 66)
        print(f"【问题】{q}")

        hits = retrieve_with_source(q)
        print("\n[第一层] 检索命中的来源：")
        for i, h in enumerate(hits, 1):
            print(f"  片段{i}: {h['source']} 第{h['chunk']}段  (相似度{h['score']:.3f})")

        print("\n[第二层] 带来源的上下文片段：")
        print("  " + build_context(hits)[:180].replace("\n", " ") + "...")

        answer = generate(q, hits)
        # Mock 只输出 [片段N]，真实模型会按要求输出 [来源: xxx]。
        # 这里做"引用格式归一化"：把片段编号补全成来源标注——真实工程里也常用后处理兜底。
        for i, h in enumerate(hits, 1):
            answer = answer.replace(
                f"[片段{i}]",
                f"[来源: {h['source']} 第{h['chunk']}段]",
            )
        print(f"\n[第三层] 生成的回答（引用已归一化）：\n  {answer}")

        check = validate_citations(answer, hits)
        print(f"\n[第四层] 引用校验：")
        print(f"  回答含引用: {check['has_citation']}")
        print(f"  引用总数 {check['cited_count']}，有效 {check['valid_count']}")
        if check["invalid"]:
            print(f"  ⚠️ 无效引用（编造/错误出处）: {check['invalid']}")
        else:
            print("  ✅ 所有引用都能对应到真实检索片段")

    # 演示校验能抓出编造引用
    print("\n" + "=" * 66)
    print("【校验能力测试】伪造一个回答，看校验能不能抓出来：")
    fake_answer = "根据资料，年假是15天 [来源: nonexistent.md 第99段]。"
    fake_hits = retrieve_with_source("年假")
    check = validate_citations(fake_answer, fake_hits)
    print(f"  伪造回答: {fake_answer}")
    print(f"  校验结果: {'⚠️ 抓出无效引用 ' + str(check['invalid']) if check['invalid'] else '未抓出'}")

    print("\n" + "=" * 66)
    print("四层溯源：保留来源 → 带编号拼接 → 强制引用 → 程序校验。")
    print("客户现场一句'这来自你们的风险台账第3段'，比任何准确率数字都管用。")
