"""
第8周 Day2：手写一次 Function Calling 的完整四步。

很多人误以为"模型调了工具"，其实是模型只输出一段 JSON 指令，
真正执行代码的是你本地的程序。这个脚本把 4 步和每轮 messages 全打印出来。
"""

import json

import agent_llm
from agent_tools import TOOL_SCHEMAS, TOOL_FUNCS, validate_arguments
from llm_client import print_header


def main():
    print_header("day2_function_call.py —— Function Calling 四步拆解")

    # 只放一个工具，便于看清单步结构
    schema = [t for t in TOOL_SCHEMAS if t["function"]["name"] == "query_risks"]

    # 第 1 步：定义工具（Schema 是给模型看的说明书）
    print("\n【第 1 步：定义工具】")
    print(json.dumps(schema, ensure_ascii=False, indent=2))

    messages = [
        {"role": "system", "content": "你是项目管理助手，涉及风险台账必须调用工具。"},
        {"role": "user", "content": "R001 风险等级是什么？"},
    ]
    print("\n【第 2 步：模型输出 tool_calls（注意：此刻还没执行任何代码）】")
    resp = agent_llm.chat(messages, tools=schema)
    print("mode:", resp["mode"])
    print("content:", repr(resp["content"]))
    print("tool_calls:", json.dumps(resp["tool_calls"], ensure_ascii=False, indent=2))

    call = resp["tool_calls"][0]
    name = call["function"]["name"]
    args = json.loads(call["function"]["arguments"])

    # 第 3 步：本地解析 + 校验 + 执行
    print("\n【第 3 步：本地执行工具】")
    err = validate_arguments(schema[0]["function"], args)
    print("Schema 校验:", "通过" if err is None else err)
    result = TOOL_FUNCS[name](args)
    print("执行结果:", json.dumps(result, ensure_ascii=False, indent=2)[:400])

    # 第 4 步：把工具结果以 role=tool 消息回传，模型再生成最终回答
    print("\n【第 4 步：结果回传 → 最终回答】")
    messages.append({
        "role": "assistant", "content": resp["content"] or "", "tool_calls": resp["tool_calls"]
    })
    messages.append({
        "role": "tool", "tool_call_id": call["id"],
        "content": json.dumps(result, ensure_ascii=False),
    })
    final = agent_llm.chat(messages, tools=schema)
    print("最终回答:", final["content"])

    print("\n【本轮完整 messages 结构（真实 API 就是这么传的）】")
    for m in messages:
        brief = (m.get("content") or "")[:80]
        extra = f" tool_calls={len(m['tool_calls'])}" if m.get("tool_calls") else ""
        extra += f" tool_call_id={m['tool_call_id']}" if m.get("tool_call_id") else ""
        print(f"  role={m['role']:<9} content={brief!r}{extra}")

    print("\n" + "=" * 60)
    print("关键认知：工具是模型选的，代码是你执行的，结果由你喂回去。")
    print("         模型全程碰不到你的数据库和文件。")


if __name__ == "__main__":
    main()
