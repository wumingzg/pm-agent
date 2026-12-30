"""
第9周 周末成品：两个真实交付场景端到端跑通。

场景 A｜风险识别：从 Excel 台账查高风险 → 建跟进待办 → 生成通知草稿
场景 B｜待办提取：从一段项目会议纪要里提取行动项 → 落盘待办 → 列清单核对

输出结构化结果，供《Agent 场景实现文档》直接引用。
"""

import local_store
from memory import ConversationMemory
from memory_agent import MemoryAgent
from orchestrator import build_ext_registry


def build():
    return MemoryAgent(
        registry=build_ext_registry(user="PMO"),
        memory=ConversationMemory(system="你是项目管理交付助手"),
        write_enabled=True,
        router_top_n=4,
    )


def scenario_a(agent: MemoryAgent) -> dict:
    print("\n" + "=" * 60)
    print("【场景 A：风险识别与处置】")
    q = "R001 风险需要处理，若等级为高就建跟进待办并通知负责人"
    r = agent.run(q, user="PMO", verbose=True)
    print("\n问：", q)
    print("答：", r["answer"][:260])
    for t in r["trace"]:
        if t["action"] != "最终回答":
            print("  ·", t["action"], "→", t.get("result", {}).get("summary", "")[:90])
    print(f"步数={r['steps']} 工具调用={len(r['tool_calls'])} 模式={r['mode']}")
    return r


def scenario_b(agent: MemoryAgent) -> dict:
    print("\n" + "=" * 60)
    print("【场景 B：会议纪要待办提取】")
    minutes = [
        "1. 提取待办：李四在24小时内书面同步客户预期，关联 R002",
        "2. 提取待办：王五本周内修复阻断级缺陷并回归，关联 R003，通知王五",
    ]
    all_runs = []
    for line in minutes:
        r = agent.run(line, user="PMO", verbose=True)
        all_runs.append(r)
        print("\n纪要：", line)
        print("答：", r["answer"][:200])
    check = agent.run("有哪些待办？", user="PMO")
    print("\n核对清单：", check["answer"][:260])
    return {"items": all_runs, "check": check}


def summary():
    print("\n" + "=" * 60)
    print("【两个场景的落盘证据】")
    todos = local_store._load_todos()
    print("待办条数:", len(todos))
    for t in todos:
        print(f"  {t['id']} | {t['title']} | {t['owner']} | {t['risk_id']} | {t['created_by']}")
    notes = [l for l in local_store.NOTIFY_FILE.read_text(encoding="utf-8").splitlines() if l.strip()] \
        if local_store.NOTIFY_FILE.exists() else []
    logs = [l for l in local_store.AUDIT_FILE.read_text(encoding="utf-8").splitlines() if l.strip()] \
        if local_store.AUDIT_FILE.exists() else []
    print("通知草稿条数:", len(notes), "（全部 delivered=False，未自动外发）")
    print("审计记录条数:", len(logs))
    print("备份文件存在:", local_store.TODOS_FILE.with_suffix(".json.bak").exists())


if __name__ == "__main__":
    local_store.reset_demo_data()
    agent = build()
    scenario_a(agent)
    scenario_b(agent)
    summary()
