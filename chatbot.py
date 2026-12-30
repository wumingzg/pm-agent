"""
Day4｜多轮对话机器人：把历史消息全发，实现“记忆”。
对应资料：FDE-第3周-Day4-多轮对话.md

Java 对照：
  - history 是 List<Map<String,String>>，客户端自己维护
  - while 循环 ≈ while(true) 读控制台输入
  - 每轮 append 两条（user + assistant），然后整个 List 发出去
"""

from llm_client import chat, print_header

SYSTEM_PROMPT = (
    "你是资深项目管理助手。回答简洁、分点、可执行。"
    "记住用户前面说过的项目背景，后续回答要结合上下文。"
)


def main():
    print_header("Day4｜多轮对话机器人")
    print("输入问题开始对话，输入“退出”结束。\n")
    print("建议测试剧本：")
    print("  你好 → 我们项目可能延期两周 → 具体有哪些风险？")
    print("  → 风险台账怎么建？ → 客户那边怎么沟通？\n")

    # history 第一项是 system，固定不动
    history = [{"role": "system", "content": SYSTEM_PROMPT}]

    while True:
        user_input = input("你: ").strip()
        if user_input in ("退出", "exit", "quit", "q"):
            print("助手: 再见，项目顺利！")
            break
        if not user_input:
            continue

        # 1) 把本轮提问加入历史
        history.append({"role": "user", "content": user_input})

        # 2) 把完整历史发给模型（这就是“记忆”的真相）
        result = chat(history, temperature=0.3, max_tokens=512)
        answer = result["content"]

        # 3) 把本轮回答也存入历史，供下一轮使用
        history.append({"role": "assistant", "content": answer})

        print(f"\n助手: {answer}")
        print(f"[上下文] {len(history)} 条 | [模式] {result['mode']} | [耗时] {result['elapsed']:.2f}s\n")


if __name__ == "__main__":
    main()
