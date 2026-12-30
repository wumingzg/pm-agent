"""
Day5｜参数与结构化输出：三段递进对比 + JSON mode 强制输出。
对应资料：FDE-第3周-Day5-参数与结构化输出.md

Java 对照：
  - json.loads() ≈ ObjectMapper.readValue()
  - response_format={"type":"json_object"} ≈ 要求返回 DTO 而非 String
"""

import json

from llm_client import chat, print_header

# 三段递进：同一件事，要求越来越明确
PROMPT_VAGUE = "分析一下项目延期的风险。"

PROMPT_JSON = (
    "分析项目延期风险，输出 JSON，包含 risk_level 字符串和 risks 数组，"
    "每个风险含 name、severity、action 三个字段。只输出 JSON，不要其他文字。"
)


def run(label: str, description: str, prompt: str, response_format=None):
    """跑一次并打印结果。"""
    print("\n" + "-" * 60)
    print(f"【{label}｜{description}】")
    print("-" * 60)

    messages = [
        {
            "role": "system",
            "content": "你是风险分析助手。回答简洁，不说空话。",
        },
        {"role": "user", "content": prompt},
    ]

    kwargs = {"temperature": 0, "max_tokens": 512}
    if response_format:
        kwargs["response_format"] = response_format

    result = chat(messages, **kwargs)
    print(result["content"])
    return result["content"]


def main():
    print_header("Day5｜参数与结构化输出：三段递进")

    # 1) 要求模糊 → 散文，程序没法解析
    vague = run("1. 要求模糊", "只说“分析风险”", PROMPT_VAGUE)

    # 2) prompt 明确要 JSON → 大概率给 JSON，但不保证合法
    json_prompt = run("2. prompt 要求 JSON", "写清楚字段，没加 response_format", PROMPT_JSON)

    # 3) JSON mode → 强制合法 JSON
    strict = run("3. JSON mode", "prompt + response_format 双保险", PROMPT_JSON, {"type": "json_object"})

    # 4) 解析验证 —— 这是结构化输出的意义所在
    print("\n" + "=" * 60)
    print("【解析验证】程序能否直接消费？")
    for label, text in (("要求模糊", vague), ("prompt要求", json_prompt), ("JSON mode", strict)):
        try:
            data = json.loads(text)
            print(f"  ✅ {label}: 解析成功，risk_level={data.get('risk_level')}，风险 {len(data.get('risks', []))} 条")
        except json.JSONDecodeError:
            print(f"  ❌ {label}: 解析失败 → 程序拿不到结构化数据，链路断在这里")

    print("\n结论：JSON mode 只保证“合法 JSON”，不保证字段齐全。")
    print("生产环境要加 schema 校验（pydantic）+ 失败重试 + 兜底逻辑。")
    print("=" * 60)


if __name__ == "__main__":
    main()
