"""
第9周 Day2：四工具 Agent + 工具路由 + 并行/串行编排。

对照三种调用：
  1. 路由：4 个工具全塞 vs 按意图缩到 2 个，看省多少 Schema token
  2. 并行：一次请求同时查风险和列待办 → 1 个批次 2 个调用并行
  3. 串行：先建待办再通知负责人 → 2 个批次，后一个等前一个结果
"""

import agent_tools_ext as ext
from local_store import reset_demo_data
from memory import ConversationMemory
from memory_agent import MemoryAgent
from orchestrator import ToolRouter, build_ext_registry

router = ToolRouter()


def demo_route():
    print("\n【1】工具路由：缩小候选集")
    for q in ("R001 风险等级是什么？",
              "有哪些待办？",
              "同时查一下风险台账和待办清单",
              "新建待办：联系接口负责人，并通知张三"):
        r = router.route(q, ext.TOOL_SCHEMAS, top_n=2)
        names = [s["function"]["name"] for s in r["candidates"]]
        print(f"  问：{q}")
        print(f"    候选 {names} | 命中分 {r['scores']} | Schema token {r['all_tokens']}→{r['chosen_tokens']}（省 {r['saved_tokens']}）")


def make_agent(write_enabled: bool, router_top_n: int | None = 2):
    return MemoryAgent(
        registry=build_ext_registry(user="PMO"),
        memory=ConversationMemory(system="你是项目管理交付助手"),
        router=router,
        write_enabled=write_enabled,
        router_top_n=router_top_n,
    )


def demo_parallel():
    print("\n【2】并行编排：一次请求同时查风险和列待办")
    agent = make_agent(write_enabled=False, router_top_n=4)
    r = agent.run("同时查一下风险台账和待办清单", verbose=True)
    print("  批次:", r["batches"])
    print("  答:", r["answer"][:180])
    print("  并行生效:", r["batches"][0]["mode"].startswith("并行"))


def demo_serial_and_guard():
    print("\n【3】串行依赖 + 写护栏对照")
    reset_demo_data()
    q = "新建待办：联系接口负责人确认联调时间，并通知张三"

    ro = make_agent(write_enabled=False, router_top_n=4)
    r_ro = ro.run(q, verbose=True)
    print("  只读模式 →", r_ro["tool_calls"])
    print("  答:", r_ro["answer"][:160])

    rw = make_agent(write_enabled=True, router_top_n=4)
    r_rw = rw.run(q, verbose=True)
    print("  授权写模式 → 批次:", r_rw["batches"])
    print("  答:", r_rw["answer"][:220])


if __name__ == "__main__":
    demo_route()
    demo_parallel()
    demo_serial_and_guard()
