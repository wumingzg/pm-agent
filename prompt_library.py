"""
Day3｜提示词版本管理：按版本号加载 + A/B 对比。
对应资料：FDE-第4周-Day3-提示词版本管理.md

Java 对照：
  - PROMPTS_DIR 相当于 classpath 下的资源目录
  - load() 相当于 ResourceBundle.getBundle()
  - 提示词和代码解耦：改提示词不用改代码
"""

from pathlib import Path

from llm_client import chat, print_header

PROMPTS_DIR = Path(__file__).parent / "prompts"
TEST_INPUT = "关键接口联调延迟 3 天，客户未知情，团队 5 人。"


def list_versions() -> list[str]:
    """列出 prompts/ 下所有 risk_v*.txt 版本。"""
    return sorted(p.stem for p in PROMPTS_DIR.glob("risk_v*.txt"))


def load(version: str) -> str:
    """按版本号加载提示词内容。"""
    path = PROMPTS_DIR / f"{version}.txt"
    if not path.exists():
        raise FileNotFoundError(f"找不到提示词版本：{version}")
    return path.read_text(encoding="utf-8")


def run_version(version: str) -> tuple[str, dict]:
    """用指定版本跑一次测试输入。"""
    prompt = load(version)
    result = chat(
        [
            {"role": "system", "content": "你是项目管理助手"},
            {"role": "user", "content": prompt + "\n【输入】" + TEST_INPUT},
        ],
        temperature=0.2,
        max_tokens=800,
    )
    return result["content"], result


def main():
    print_header("Day3｜提示词版本管理 + A/B 对比")

    versions = list_versions()
    print(f"\n发现 {len(versions)} 个版本：{', '.join(versions)}\n")
    print(f"固定测试输入：{TEST_INPUT}")

    outputs = {}
    for v in versions:
        print("\n" + "=" * 60)
        print(f"【{v}】")
        print("=" * 60)
        answer, meta = run_version(v)
        outputs[v] = answer
        print(answer)
        print(f"[token] {meta['prompt_tokens']}+{meta['completion_tokens']}")

    # 简单 A/B 判断：能不能被 json.loads 解析
    import json
    print("\n" + "=" * 60)
    print("【A/B 评估】格式可解析性")
    for v, answer in outputs.items():
        try:
            json.loads(answer)
            print(f"  {v}: ✅ 可解析为 JSON，能直接进系统")
        except json.JSONDecodeError:
            print(f"  {v}: ❌ 散文输出，程序拿不到结构化数据")

    print("\n【结论】")
    print("  v1 能看，但不能进系统；v2 字段固定，可直接被程序消费。")
    print("  代价是 v2 的提示词和输出都更长，token 成本更高。")
    print("  选哪版取决于客户更在乎「能看」还是「能进系统」。")
    print("  动手：复制 risk_v2.txt 为 risk_v3.txt，加一条约束再跑。")
    print("=" * 60)


if __name__ == "__main__":
    main()
