"""
第8周 Day4：单工具 Agent——问风险 → 调工具 → 回答，完整闭环。

只给 Agent 一个 query_risks 工具，先跑通最小可用闭环，
再看"超出工具能力"的问题它怎么处理（不瞎编）。
"""

import json

from agent_core import Agent, ToolRegistry
from agent_tools import TOOL_FUNCS, TOOL_SCHEMAS
from llm_client import print_header


def build_single_tool_agent() -> Agent:
    schema = next(t["function"] for t in TOOL_SCHEMAS if t["function"]["name"] == "query_risks")
    reg = ToolRegistry()
    reg.register(
        schema["name"], schema["description"], schema["parameters"]["properties"],
        func=TOOL_FUNCS[schema["name"]],
        required=schema["parameters"].get("required"),
    )
    return Agent(reg, max_steps=4)


def main():
    print_header("day4_agent_single.py —— 单工具 Agent 完整闭环")
    agent = build_single_tool_agent()
    print("已注册工具：", [t["function"]["name"] for t in agent.registry.schemas()])

    questions = [
        "R001 风险等级是什么？",
        "有哪些高风险？",
        "公司年假有几天？",   # 工具查不到，看它会不会胡编
    ]
    for q in questions:
        print("\n" + "-" * 60)
        print(f"问：{q}")
        r = agent.run(q, verbose=True)
        print(f"  状态={r['status']} 步数={r['steps']} 模式={r['mode']}")
        print(f"  答：{r['answer']}")
        if r["status"] == "done":
            print(f"  token：{r['usage']['prompt_tokens']}+{r['usage']['completion_tokens']}")

    print("\n" + "=" * 60)
    print("要点：单工具闭环 = 模型选工具 + 本地执行 + 结果回传 + 终止判断。")
    print("      第 3 问Mock 不走工具，真实模型遇到百科类问题也不该硬调风险台账。")


if __name__ == "__main__":
    main()
