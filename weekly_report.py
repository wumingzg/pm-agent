"""
Day5｜周报生成器：阶段 1 的第一个完整 AI 应用。
串起：提示词四要素 + LLM API + 文件读写 + 错误处理。
对应资料：FDE-第4周-Day5-周报生成器.md
"""

from pathlib import Path

from llm_client import chat, print_header

BASE = Path(__file__).parent
OUTPUT_FILE = BASE / "weekly_report_output.md"

# 四要素（提示词可抽到 prompts/weekly_v1.txt 做版本化）
SYSTEM_PROMPT = """【角色】你是资深项目经理，擅长写专业周报。
【任务】把输入零散的进度要点整理成结构化周报。
【格式】四段：本周完成 / 风险阻塞 / 下周计划 / 需协调事项，每段 2~4 条。
【约束】
- 只基于输入信息，不编造未提及的进度
- 输入没提到的段落写「无」
- 每条一句话，动词开头（完成/发现/推进/需...）"""

SAMPLE_NOTES = """需求评审通过，接口开发完成80%
发现2个阻塞：第三方接口未提供、测试环境不稳定
下周要启动集成测试，需要资源方确认联调窗口
客户那边还不知道可能延期"""


def generate(notes: str) -> str:
    """调模型生成周报。temperature 低，保证稳定输出。"""
    result = chat(
        [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": notes},
        ],
        temperature=0.2,   # 周报要确定性，不要创意
        max_tokens=800,
    )
    return result["content"]


def save(report: str, path: Path) -> None:
    """存档到 Markdown 文件。"""
    path.write_text(f"# 周报（AI 生成）\n\n{report}\n", encoding="utf-8")


def main():
    print_header("Day5｜周报生成器（阶段 1 成品）")

    print("\n【输入：零散进度要点】")
    print("-" * 60)
    print(SAMPLE_NOTES)
    print("-" * 60)

    print("\n【生成中】")
    try:
        report = generate(SAMPLE_NOTES)
    except Exception as e:
        print(f"生成失败：{e}")
        return

    print("\n【生成的周报】")
    print("=" * 60)
    print(report)
    print("=" * 60)

    try:
        save(report, OUTPUT_FILE)
        print(f"\n✅ 已保存到：{OUTPUT_FILE}")
    except OSError as e:
        print(f"⚠️ 存档失败（不影响生成）：{e}")

    print("\n【面试讲法】")
    print("  输入零散要点 → 四要素提示词 → DeepSeek API（temperature=0.2）")
    print("  → 结构化周报 → 文件存档。30 秒能演示。")


if __name__ == "__main__":
    main()
