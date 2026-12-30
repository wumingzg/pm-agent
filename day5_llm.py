"""
Day2｜单次调用：发一个请求，打印完整过程。
对应资料：FDE-第3周-Day2-单次调用.md

Java 对照：
  - body 是 Map<String,Object>
  - requests.post(..., json=body) ≈ RestTemplate.postForObject(..., body, Map.class)
  - time.perf_counter() ≈ System.nanoTime()
"""

import json

from llm_client import chat, print_header, MODEL


def main():
    print_header("Day2｜单次调用演示")

    # ---------- 1. 组装请求体 ----------
    messages = [
        {
            "role": "system",
            "content": "你是资深项目管理助手，回答简洁、分点、可执行，不说空话。",
        },
        {
            "role": "user",
            "content": "我们项目可能延期两周，怎么识别风险？",
        },
    ]

    print("\n【请求体】")
    body_preview = {
        "model": MODEL,
        "messages": messages,
        "temperature": 0.3,
        "max_tokens": 512,
    }
    print(json.dumps(body_preview, ensure_ascii=False, indent=2))

    # ---------- 2. 调用 ----------
    print("\n【发起请求】")
    result = chat(messages, temperature=0.3, max_tokens=512)

    # ---------- 3. 打印结果 ----------
    print("\n【响应】")
    print(result["content"])

    print("\n【运行信息】")
    print(f"  模式：{result['mode']}")
    print(f"  耗时：{result['elapsed']:.3f} 秒")
    print(f"  输入 token：{result['prompt_tokens']}")
    print(f"  输出 token：{result['completion_tokens']}")

    if result["mode"] == "Mock":
        print("\n  提示：当前为 Mock 模式。复制 .env.example 为 .env 并填入")
        print("  DEEPSEEK_API_KEY 后，重新运行即自动切换为真实模型。")


if __name__ == "__main__":
    main()
