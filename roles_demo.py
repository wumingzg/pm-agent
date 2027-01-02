"""
Day3｜三角色对比实验：同一个问题，两种 system，看人设如何改变回答。
对应资料：FDE-第3周-Day3-messages三角色.md
"""

from llm_client import chat, print_header


# 两种人设，只有 system 不同
GENERAL_SYSTEM = "你是一个有帮助的 AI 助手。"

PM_SYSTEM = (
    "你是 PMP 认证的资深项目经理。回答必须："
    "①先给风险等级（高/中/低）"
    "②列出 3 个具体动作"
    "③标注责任人和时间点。"
    "用表格输出"
    "不说空话，不给泛泛建议。"
)

QUESTION = "我们项目可能延期两周，怎么办？"


def ask(system: str, label: str) -> str:
    """发一次请求，返回回答。"""
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": QUESTION},
    ]
    result = chat(messages, temperature=0.3, max_tokens=512)
    return result["content"]


def main():
    print_header("Day3｜system prompt 人设对比实验")
    print(f"\n统一问题：{QUESTION}\n")

    print("-" * 60)
    print("【A. 通用助手】")
    print("-" * 60)
    print(ask(GENERAL_SYSTEM, "通用"))

    print("\n" + "-" * 60)
    print("【B. 项目管理助手】")
    print("-" * 60)
    print(ask(PM_SYSTEM, "PM"))

    print("\n" + "=" * 60)
    print("【观察点】")
    print("  1. 通用助手有没有给结构？（通常泛泛而谈）")
    print("  2. PM 助手有没有按 system 要求分点、标责任人？（人设生效）")
    print("  3. 模型没变，变的是 system —— 这就是提示词工程的起点。")
    print("=" * 60)
    print("\n动手：改 PM_SYSTEM，加一句“用表格输出”，重新跑，看它听不听话。")


if __name__ == "__main__":
    main()
