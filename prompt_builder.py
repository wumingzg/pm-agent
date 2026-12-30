"""
Day1｜提示词四要素构建器：角色 / 任务 / 格式 / 约束。
对应资料：FDE-第4周-Day1-提示词四要素.md

Java 对照：
  - build_prompt() ≈ StringBuilder 拼模板，但结构固定不漏字段
  - 四要素相当于一个 PromptConfig DTO 的四个必填字段
"""

from llm_client import chat, print_header


def build_prompt(role: str, task: str, fmt: str, constraints: list[str], context: str) -> str:
    """四要素拼装器：把散落字段拼成一条完整提示词。"""
    parts = [
        f"【角色】{role}",
        f"【任务】{task}",
        f"【格式】{fmt}",
        "【约束】",
    ]
    parts += [f"- {c}" for c in constraints]
    parts += ["", "【输入信息】", context]
    return "\n".join(parts)


def main():
    print_header("Day1｜提示词四要素构建器")

    # ---------- 四要素定义 ----------
    role = "你是 PMP 认证的资深项目经理，擅长风险识别与应对。"
    task = "分析输入的项目情况，识别所有风险并给出应对动作。"
    fmt = "分点列出，每条形如：等级｜风险描述｜应对动作"
    constraints = [
        "只基于输入中提供的信息，不编造未提及的事实",
        "不说「建议加强沟通」这类空话，动作必须可执行",
        "无法确定等级时标注「待确认」，不要猜测",
    ]
    context = "关键接口联调延迟 3 天，客户尚不知情，团队 5 人。"

    prompt = build_prompt(role, task, fmt, constraints, context)

    print("\n【构建出的完整提示词】")
    print("-" * 60)
    print(prompt)
    print("-" * 60)

    # ---------- 调模型 ----------
    print("\n【模型回答】")
    result = chat(
        [
            {"role": "system", "content": "你是项目管理助手"},
            {"role": "user", "content": prompt},
        ],
        temperature=0.2,
        max_tokens=512,
    )
    print(result["content"])
    print(f"\n[模式] {result['mode']} | [token] {result['prompt_tokens']}+{result['completion_tokens']}")

    print("\n【观察点】")
    print("  1. 角色 → 回答专业度")
    print("  2. 任务 → 有没有答到点上")
    print("  3. 格式 → 结构是否统一")
    print("  4. 约束 → 有没有编造、有没有空话")
    print("\n动手：改 constraints，加一条「每条不超过 20 字」，重跑看变化。")


if __name__ == "__main__":
    main()
