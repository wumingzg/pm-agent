"""
第9周 Day1：给 Agent 加对话历史管理。

演示三件事：
  1. 短期窗口按轮次裁剪，且 assistant(tool_calls) 与 role=tool 配对不被拆散
  2. 长期记忆落 JSON，按 scope 读取并注入 system
  3. 带记忆的 Agent 连问两轮，看历史轮次怎么进 messages
"""

import json
from pathlib import Path

from memory import ConversationMemory, LongTermMemory, estimate_tokens
from memory_agent import MemoryAgent
from orchestrator import build_ext_registry

DEMO_LONG_TERM = Path(__file__).parent / "data" / "demo_long_term.json"


def demo_short_term():
    print("\n【1】短期记忆：按轮次裁剪 + tool 配对保护")
    mem = ConversationMemory(system="你是项目管理助手", max_turns=3, token_budget=500)
    for i in range(1, 6):
        mem.add_turn([
            {"role": "user", "content": f"第 {i} 轮：查询风险编号 R00{i} 的等级、负责人、应对措施和最新进展。"},
            {"role": "assistant", "content": "", "tool_calls": [
                {"id": f"c{i}", "type": "function",
                 "function": {"name": "query_risks",
                              "arguments": json.dumps({"risk_id": f"R00{i}"}, ensure_ascii=False)}}
            ]},
            {"role": "tool", "tool_call_id": f"c{i}",
             "content": json.dumps({"ok": True, "summary": f"R00{i} 等级高，负责人张三"}, ensure_ascii=False)},
        ])
    ok, msg = ConversationMemory.check_integrity(mem.build_messages())
    print("  原始 5 轮 → 裁剪后:", mem.stats())
    print("  保留轮次:", [t[0]["content"][:6] for t in mem.turns])
    print("  消息配对校验:", ok, msg)

    # 对照：如果粗暴 slice 最后 4 条，会发生什么
    raw = mem.build_messages()
    bad = raw[-4:]
    bad_ok, bad_msg = ConversationMemory.check_integrity(bad)
    print("  对照·直接 messages[-4:] →", bad_ok, bad_msg, "（真实 API 会报 400）")


def demo_long_term():
    print("\n【2】长期记忆：落盘 + scope 隔离 + 注入 system")
    if DEMO_LONG_TERM.exists():
        DEMO_LONG_TERM.unlink()
    ltm = LongTermMemory(DEMO_LONG_TERM)
    m1 = ltm.add("alpha 项目每周五 17:00 前交风险周报", scope="alpha", tags=["节奏", "周报"])
    m2 = ltm.add("客户对外沟通必须先经 PMO 书面确认", scope="PMO", tags=["纪律"])
    ltm.add("高风险项必须当天指定负责人", scope="global", tags=["规则"])
    print("  写入 3 条:", [m["id"] for m in (m1, m2)])
    print("  scope=alpha 可见:", len(ltm.search(scope="alpha")), "条（含 global）")
    print("  scope=guest 可见:", len(ltm.search(scope="guest")), "条（仅 global）")
    print("  关键词命中:", [i["fact"] for i in ltm.search("周报")])
    print("  注入 system 的摘要:\n   ", ltm.summary(scope="alpha").replace("\n", "\n    "))
    ltm.forget(m1["id"])
    print("  forget 后 alpha 可见:", len(ltm.search(scope="alpha")), "条")


def demo_memory_agent():
    print("\n【3】带记忆的多轮对话")
    ltm = LongTermMemory(DEMO_LONG_TERM)
    ltm.add("负责人张三关注接口联调风险", scope="PMO", tags=["偏好"])
    mem = ConversationMemory(system="你是项目管理交付助手", max_turns=5, token_budget=1800)
    agent = MemoryAgent(registry=build_ext_registry(), memory=mem, long_term=ltm,
                        write_enabled=False)
    for q in ("R001 风险等级是什么？", "R003 风险等级是什么？"):
        r = agent.run(q, user="PMO")
        print(f"  问：{q}")
        print(f"  答：{r['answer'][:110]}...")
        print(f"  历史轮数={mem.stats()['turns']} 估算 token={mem.stats()['tokens']} 完整性={ConversationMemory.check_integrity(mem.build_messages())[0]}")
    print("  长期记忆是否注入 system:", "张三关注接口联调风险" in agent._system_prompt("PMO"))
    DEMO_LONG_TERM.unlink(missing_ok=True)


if __name__ == "__main__":
    demo_short_term()
    demo_long_term()
    demo_memory_agent()
