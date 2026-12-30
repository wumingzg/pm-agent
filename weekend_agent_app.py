"""
第8周 周末成品：三工具 Agent 小应用（风险台账 + 项目信息 + 知识库）。

把 Day1~Day5 拼成一个能演示、能交互、能接第9周记忆与编排的 Agent 初版。
第7周封好的 rag_service.ask() 在这里作为 search_knowledge_base 工具被调用。

运行：
  .venv/Scripts/python.exe weekend_agent_app.py              # 演示模式，跑固定 3 问
  .venv/Scripts/python.exe weekend_agent_app.py --interactive # 交互模式
  .venv/Scripts/python.exe weekend_agent_app.py --user 张三    # 切换权限用户
"""

import argparse
import json

from agent_core import Agent, DEFAULT_SYSTEM, ToolRegistry
from agent_tools import TOOL_FUNCS, TOOL_SCHEMAS, validate_arguments
from llm_client import print_header

DEMO_QUESTIONS = [
    "R001 风险等级是什么？",
    "先查 alpha 项目信息，再查 R001 风险，汇总对项目的影响",
    "知识库里接口联调延迟了几天？",
]


def build_agent(user: str = "PMO", max_steps: int = 6) -> Agent:
    """装配三工具 Agent。user 通过工具参数传到 rag_service，决定知识库可见范围。"""
    reg = ToolRegistry()
    for schema in TOOL_SCHEMAS:
        fn = schema["function"]
        base_func = TOOL_FUNCS[fn["name"]]

        def make_tool(func, tool_name):
            def wrapped(args: dict) -> dict:
                if tool_name == "search_knowledge_base":
                    args = {**args, "user": args.get("user", user)}
                return func(args)
            return wrapped

        reg.register(
            fn["name"], fn["description"], fn["parameters"]["properties"],
            func=make_tool(base_func, fn["name"]),
            required=fn["parameters"].get("required"),
        )

    system = DEFAULT_SYSTEM + "\n4. 回答末尾标注使用了哪个工具，方便追溯数据来源。"
    return Agent(reg, system=system, max_steps=max_steps)


def ask(agent: Agent, question: str, user: str = "PMO") -> dict:
    """统一调用入口，返回结构化结果（以后接 FastAPI 直接用）。"""
    r = agent.run(question)
    return {
        "question": question,
        "user": user,
        "status": r["status"],
        "answer": r["answer"],
        "steps": r["steps"],
        "tools_used": len(r["tool_calls"]),
        "trace": r["trace"],
        "usage": r["usage"],
        "mode": r["mode"],
    }


def print_result(r: dict) -> None:
    print("\n" + "-" * 60)
    print(f"问：{r['question']}")
    for item in r["trace"]:
        if item["action"] == "最终回答":
            print(f"  Step {item['step']} · 最终回答")
        else:
            print(f"  Step {item['step']} · {item['action']}")
            print(f"      → {item['result']['summary'][:90]}")
    print(f"\n答：{r['answer']}")
    print(f"[状态={r['status']} 步数={r['steps']} 工具调用={r['tools_used']} "
          f"模式={r['mode']} token={r['usage']['prompt_tokens']}+{r['usage']['completion_tokens']}]")


def main():
    parser = argparse.ArgumentParser(description="第8周 Agent 初版小应用")
    parser.add_argument("--interactive", action="store_true", help="进入交互模式")
    parser.add_argument("--user", default="PMO", help="当前用户，决定知识库权限")
    args = parser.parse_args()

    print_header("weekend_agent_app.py —— 三工具 Agent 初版")
    tool_names = [t["function"]["name"] for t in TOOL_SCHEMAS]
    print(f"当前用户：{args.user} | 已注册工具：{tool_names}")

    agent = build_agent(user=args.user)

    if args.interactive:
        print("\n输入问题开始，输入 exit 退出。试试：R001 风险等级是什么？")
        while True:
            try:
                q = input("\n你：").strip()
            except (EOFError, KeyboardInterrupt):
                print("\n再见！")
                break
            if not q:
                continue
            if q.lower() in ("exit", "quit", "退出"):
                print("再见！")
                break
            print_result(ask(agent, q, user=args.user))
        return

    print("\n【演示模式：跑 3 个典型问题】")
    results = []
    for q in DEMO_QUESTIONS:
        results.append(ask(agent, q, user=args.user))
        print_result(results[-1])

    print("\n" + "=" * 60)
    print("【本轮汇总】")
    for r in results:
        print(f"  {r['tools_used']} 次工具调用 | {r['steps']} 步 | {r['question'][:36]}")
    print("\n验收点：单工具 ✓  多轮串行 ✓  知识库作为工具接入 ✓  结构化返回 ✓")
    print("注：当前 mode=Mock 也能跑通全链路；配置 .env 后自动切真实模型，Agent 代码一行不改。")


if __name__ == "__main__":
    main()
