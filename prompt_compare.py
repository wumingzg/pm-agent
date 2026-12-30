"""
Day2｜三种提示策略对比：Zero-shot / Few-shot / CoT。
对应资料：FDE-第4周-Day2-few-shot与CoT.md

同一任务，三种提示词，看输出差异。
"""

from llm_client import chat, print_header

TASK = "判断项目延期情况的风险等级，并给出一句应对建议。"

# 1) Zero-shot：只给指令
ZERO_SHOT = (
    f"{TASK}\n"
    "项目情况：关键接口联调延迟 3 天，客户未知情。"
)

# 2) Few-shot：给两个输入→输出样例
FEW_SHOT = (
    f"{TASK}\n"
    "参考示例（请模仿示例的输出格式）：\n"
    "示例1 输入：非关键任务延迟 1 天，已同步客户\n"
    "示例1 输出：低\n"
    "示例2 输入：关键路径延迟 5 天，客户未知情\n"
    "示例2 输出：高\n"
    "现在判断——项目情况：关键接口联调延迟 3 天，客户未知情。"
)

# 3) CoT：要求分步推理
COT = (
    f"{TASK}\n"
    "请一步步思考，先输出推理过程，再给结论。\n"
    "推理格式：\n"
    "步骤1：提取输入中的关键信息\n"
    "步骤2：对照判定标准\n"
    "步骤3：得出结论\n"
    "项目情况：关键接口联调延迟 3 天，客户未知情。"
)


def run(label: str, prompt: str) -> str:
    print("\n" + "-" * 60)
    print(f"【{label}】")
    print("-" * 60)
    print("提示词：\n" + prompt)
    print("\n回答：")
    result = chat(
        [{"role": "system", "content": "你是项目管理助手"}, {"role": "user", "content": prompt}],
        temperature=0.2,
        max_tokens=512,
    )
    print(result["content"])
    print(f"[token] {result['prompt_tokens']}+{result['completion_tokens']}")
    return result["content"]


def main():
    print_header("Day2｜Zero-shot / Few-shot / CoT 对比")

    run("1. Zero-shot｜只给指令", ZERO_SHOT)
    run("2. Few-shot｜给 2 个样例", FEW_SHOT)
    run("3. CoT｜要求分步推理", COT)

    print("\n" + "=" * 60)
    print("【观察点】")
    print("  1. Zero-shot：简短，但没有结构")
    print("  2. Few-shot：学着样例的格式输出（竖线分隔）")
    print("  3. CoT：先列推理步骤，再给结论")
    print("\n【选择原则】")
    print("  先试 zero-shot → 格式不对加 few-shot → 判断复杂上 CoT")
    print("  不要一上来就堆：样例和推理都要额外花 token")
    print("=" * 60)


if __name__ == "__main__":
    main()
