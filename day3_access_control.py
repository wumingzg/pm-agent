"""
第7周 Day3：元数据 + 权限隔离。

企业 RAG 的必答题：A 项目的员工不能通过问答看到 B 项目的机密。
实现：文档入库时打 project 标签（meta），检索时传 where={'project': ...}。

这和 vector_store.py 第5周演示的 where 过滤是同一套机制，
这里放进 pipeline.ask(where=...) 走完整链路，并加一层"用户→可见项目"的映射。

Java 对照：数据权限 / 行级权限（按 tenant_id 过滤查询）。
"""

from llm_client import print_header
from rag_pkg import RAGPipeline, load_excel, load_markdown_dir

# 用户 → 可见项目（真实系统来自登录态 / RBAC 表）
USER_PROJECTS = {
    "张三": {"alpha"},            # 只能看 alpha 项目
    "王五": {"beta"},             # 只能看 beta 项目
    "PMO": {"alpha", "beta"},     # 都能看
}


def visible_projects(user: str) -> set[str]:
    return USER_PROJECTS.get(user, set())


def ask_as(p: RAGPipeline, user: str, question: str) -> dict:
    """按用户权限过滤后检索。多项目用 where 单值查多次再合并（手写库的限制）。"""
    projects = visible_projects(user)
    if not projects:
        return {"decision": "拒绝", "answer": f"用户「{user}」无可见项目", "hits": [], "top_score": 0}

    all_hits = []
    for proj in projects:
        all_hits.extend(p.ask(question, where={"project": proj})["hits"])
    all_hits.sort(key=lambda h: h["score"], reverse=True)
    top_hits = all_hits[:3]

    result = p.generator.generate(question, top_hits)
    result["user"] = user
    result["visible_projects"] = sorted(projects)
    return result


def main():
    print_header("day3_access_control.py —— 元数据权限隔离")

    # 建库：md 文档归 alpha，Excel 台账按行里的"所属项目"分
    docs = load_markdown_dir("sample_docs", project="alpha")
    excel_docs = load_excel("risk_register.xlsx", project="mixed")
    for d in excel_docs:
        proj = "beta" if "beta" in d.text else "alpha"
        d.meta["project"] = proj  # 按行内容覆盖项目标签
    p = RAGPipeline().build(docs + excel_docs, size=250, overlap=40)
    print(f"\n建库 {len(p)} 块，项目分布：alpha / beta")

    q = "阻断级缺陷的应对措施是什么？"  # 这是 beta 项目的 R003
    for user in ["张三", "王五", "PMO"]:
        r = ask_as(p, user, q)
        print("\n" + "-" * 58)
        print(f"用户：{user}（可见 {r['visible_projects']}）提问：{q}")
        print(f"  决策={r['decision']} top_score={r['top_score']:.3f}")
        sources = [f"{h['source']}({h['meta']['project']})" for h in r["hits"]]
        print(f"  命中来源={sources}")
        print(f"  答：{r['answer'][:80]}")

    print("\n" + "=" * 58)
    print("关键：张三(仅alpha)看不到 beta 的阻断级缺陷；王五(仅beta)能答。")
    print("      权限在检索层做，不在生成层——越权内容根本不进 Prompt。")


if __name__ == "__main__":
    main()
