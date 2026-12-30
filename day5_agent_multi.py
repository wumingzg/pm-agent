"""
第8周 Day5：多轮工具调用——一次请求里连调两个工具，把结果串起来。

问题："先查 alpha 项目信息，再查 R001 风险，汇总它对项目的影响。"
期望路径：Step1 get_project_info → Step2 query_risks → Step3 汇总回答。
"""

from agent_core import ToolRegistry
from agent_tools import TOOL_FUNCS, TOOL_SCHEMAS
from llm_client import print_header


def build_two_tool_agent():
    reg = ToolRegistry()
    for t in TOOL_SCHEMAS:
        fn = t["function"]
        if fn["name"] not in ("get_project_info", "query_risks"):
            continue
        reg.register(
            fn["name"], fn["description"], fn["parameters"]["properties"],
            func=TOOL_FUNCS[fn["name"]],
            required=fn["parameters"].get("required"),
        )
    return reg


def show_trace(r: dict) -> None:
    print("\n【执行轨迹】")
    for item in r["trace"]:
        if item["action"] == "最终回答":
            print(f"  Step {item['step']} · 最终回答")
        else:
            print(f"  Step {item['step']} · {item['action']}")
            print(f"      → {item['result']['summary'][:100]}")


def main():
    print_header("day5_agent_multi.py —— 多轮工具调用与结果串联")
    from agent_core import Agent
    agent = Agent(build_two_tool_agent(), max_steps=5)
    print("已注册工具：", [t["function"]["name"] for t in agent.registry.schemas()])

    print("\n" + "=" * 60)
    print("场景 A：多步串行（先查项目，再查风险）")
    q = "先查 alpha 项目信息，再查 R001 风险，汇总对项目的影响"
    print("问：", q)
    r = agent.run(q, verbose=True)
    show_trace(r)
    print(f"\n状态={r['status']} 步数={r['steps']} 调用次数={len(r['tool_calls'])}")
    print("答：", r["answer"])

    print("\n" + "=" * 60)
    print("场景 B：只需一步（只问风险）")
    q2 = "R001 风险等级是什么？"
    print("问：", q2)
    r2 = agent.run(q2, verbose=True)
    show_trace(r2)
    print(f"\n状态={r2['status']} 步数={r2['steps']} 调用次数={len(r2['tool_calls'])}")
    print("答：", r2["answer"])

    print("\n" + "=" * 60)
    print("要点：多轮不是把两个工具一次全塞给模型，而是每轮把上一轮的")
    print("      tool 结果喂回去，让模型自己决定下一步——这就是 ReAct 的'循环'。")


if __name__ == "__main__":
    main()
