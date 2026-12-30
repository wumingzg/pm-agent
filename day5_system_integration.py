"""
第9周 Day5：系统集成——让 Agent 真读写本地数据文件。

打通三类本地数据：
  risk_register.xlsx（第7周生成，读）
  data/todos.json   （本周新建，读写 + 写前备份）
  data/notifications.jsonl（本周新建，追加写，不自动外发）

安全护栏（客户现场必问）：
  默认只读；--allow-write 开启写权限；每次写操作落 audit.jsonl；通知 delivered=False
"""

import argparse
import json

import local_store
from memory import ConversationMemory
from memory_agent import MemoryAgent
from orchestrator import build_ext_registry


def make_agent(write_enabled: bool):
    return MemoryAgent(
        registry=build_ext_registry(user="PMO"),
        memory=ConversationMemory(system="你是项目管理交付助手"),
        write_enabled=write_enabled,
        router_top_n=4,
    )


def show_files():
    print("\n【落盘文件核验】")
    for p in (local_store.TODOS_FILE,
              local_store.TODOS_FILE.with_suffix(".json.bak"),
              local_store.NOTIFY_FILE,
              local_store.AUDIT_FILE):
        exists = p.exists()
        size = p.stat().st_size if exists else 0
        print(f"  {p.name:24s} 存在={exists} 字节={size}")
    if local_store.TODOS_FILE.exists():
        todos = json.loads(local_store.TODOS_FILE.read_text(encoding="utf-8"))
        print("  todos.json 内容:", [(t["id"], t["title"], t["status"]) for t in todos])
    if local_store.NOTIFY_FILE.exists():
        notes = [json.loads(l) for l in local_store.NOTIFY_FILE.read_text(encoding="utf-8").splitlines() if l.strip()]
        print("  通知草稿:", [(n["id"], n["owner"], n["delivered"]) for n in notes])
    if local_store.AUDIT_FILE.exists():
        logs = [json.loads(l) for l in local_store.AUDIT_FILE.read_text(encoding="utf-8").splitlines() if l.strip()]
        print("  审计记录:", [(l["action"], l["user"], l["ok"]) for l in logs])


def main():
    parser = argparse.ArgumentParser(description="第9周 Day5 系统集成演示")
    parser.add_argument("--allow-write", action="store_true", help="开启本地写权限")
    args = parser.parse_args()

    local_store.reset_demo_data()
    print("=" * 60)
    print("【场景：读 Excel 风险台账 → 建待办 → 生成通知草稿】")
    agent = make_agent(write_enabled=args.allow_write)
    print("写权限:", "开启" if args.allow_write else "关闭（只读）")

    questions = [
        "R001 风险等级是什么？",
        "新建待办：联系接口负责人确认联调时间，并通知张三",
        "新建待办：24小时内书面同步客户预期，关联 R002",
        "有哪些待办？",
    ]
    for q in questions:
        r = agent.run(q, user="PMO")
        print(f"\n问：{q}")
        print(f"答：{r['answer'][:220]}")
        print(f"    工具={r['tool_calls']} 模式={r['mode']}")

    show_files()
    print("\n护栏验证：写操作默认关闭，加 --allow-write 才真正落盘；通知只写本地 delivered=False")


if __name__ == "__main__":
    main()
