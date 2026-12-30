"""
第8周 Day3：工具 Schema 设计——描述写得好不好，直接决定 Agent 能不能选对工具。

对比"烂 Schema"和"好 Schema"，再跑一组参数校验用例，看校验器挡住什么。
"""

import json

from agent_core import ToolRegistry
from agent_tools import TOOL_SCHEMAS, validate_arguments
from llm_client import print_header

BAD_SCHEMA = {
    "type": "function",
    "function": {
        "name": "tool1",
        "description": "查一下",
        "parameters": {
            "type": "object",
            "properties": {"x": {"type": "string"}},
        },
    },
}

GOOD_SCHEMA = TOOL_SCHEMAS[0]  # query_risks


def main():
    print_header("day3_tool_schema.py —— 工具 Schema 设计对比")

    print("\n【一、烂 Schema vs 好 Schema】")
    print("\n--- 烂：模型看不出该什么时候调、参数填什么 ---")
    print(json.dumps(BAD_SCHEMA, ensure_ascii=False, indent=2))
    print("\n--- 好：name 见名知意、description 写清触发条件、参数有约束 ---")
    print(json.dumps(GOOD_SCHEMA, ensure_ascii=False, indent=2))

    print("\n【二、四条设计原则】")
    print("  1. name：动词 + 对象，如 query_risks，别叫 tool1 / handle")
    print("  2. description：写清'什么时候用'和'返回什么'，这是模型选工具的唯一依据")
    print("  3. 参数：能枚举就 enum，能必填就 required，additionalProperties=False 挡乱填")
    print("  4. 粒度：一个工具做一件事；别造一个万能 do_everything(args)")

    print("\n【三、参数校验用例（模型会幻觉参数，必须校验）】")
    schema = GOOD_SCHEMA["function"]
    cases = [
        ("合法：按编号查", {"risk_id": "R001"}),
        ("合法：按等级+项目查", {"level": "高", "project": "alpha"}),
        ("非法：等级不在枚举里", {"level": "紧急"}),
        ("非法：凭空造参数", {"risk_code": "R001"}),
        ("非法：类型不对", {"risk_id": 123}),
        ("非法：项目不在枚举里", {"project": "gamma"}),
    ]
    for label, args in cases:
        err = validate_arguments(schema, args)
        print(f"  {label:<26} args={json.dumps(args, ensure_ascii=False):<40} "
              f"→ {'通过' if err is None else err}")

    print("\n【四、把 Schema 注册进 ToolRegistry】")
    reg = ToolRegistry()
    for t in TOOL_SCHEMAS:
        fn = t["function"]
        reg.register(
            fn["name"], fn["description"], fn["parameters"]["properties"],
            func=lambda args, n=fn["name"]: {"ok": True, "summary": f"模拟执行 {n}"},
            required=fn["parameters"].get("required"),
        )
    print("  已注册工具：", [t["function"]["name"] for t in reg.schemas()])
    print("  调用不存在的工具：", reg.call("drop_database", {}))
    print("  调用参数非法：", reg.call("query_risks", {"level": "紧急"}))


if __name__ == "__main__":
    main()
