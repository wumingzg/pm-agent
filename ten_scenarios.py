"""
Day4｜10 场景提示词批量练习：每个场景跑 3 个输入。
对应资料：FDE-第4周-Day4-十场景练习.md

配置驱动：加场景只加数据，不改逻辑（Map<String, ScenarioConfig>）。
"""

from llm_client import chat, print_header
from prompt_builder import build_prompt

SCENARIOS = {
    "会议纪要摘要": {
        "role": "你是项目管理助手，擅长提炼会议要点",
        "task": "把会议记录压缩成分点摘要",
        "format": "3~5 条要点，每条一句话",
        "constraints": ["只保留结论和待办", "不重复原文"],
        "samples": [
            "会上讨论了延期，决定加一个人，下周三再评",
            "评审通过需求，接口留到下周，风险是外部依赖",
            "客户要加功能，PM 说要走变更流程",
        ],
    },
    "待办提取": {
        "role": "你是项目管理助手，擅长从会议纪要提取行动项",
        "task": "从输入文本中提取所有待办事项",
        "format": "每条：任务 | 责任人 | 截止日",
        "constraints": ["只提取明确提到的", "没写责任人填「未指定」"],
        "samples": [
            "张三周五前完成接口文档",
            "李四下周评审需求，王五跟进测试",
            "大家尽快把问题解决了",
        ],
    },
    "风险识别": {
        "role": "你是 PMP 认证项目经理，擅长风险识别",
        "task": "识别输入中的项目风险",
        "format": "等级｜风险描述｜应对动作",
        "constraints": ["只基于输入信息", "动作必须可执行"],
        "samples": [
            "关键路径延迟 3 天，客户未知情",
            "核心开发离职，交接只做了一半",
            "测试环境不稳定，但不影响里程碑",
        ],
    },
    "周报生成": {
        "role": "你是资深项目经理，擅长写专业周报",
        "task": "把进度要点整理成结构化周报",
        "format": "本周完成 / 风险阻塞 / 下周计划 / 需协调",
        "constraints": ["只基于输入信息", "没提到的段落写「无」"],
        "samples": [
            "评审通过，接口开发 80%，发现 2 个阻塞",
            "本周什么都没做，下周继续",
            "上线完成，客户反馈良好，无风险",
        ],
    },
    "文档问答": {
        "role": "你是制度问答助手",
        "task": "基于给定片段回答问题",
        "format": "先给答案，再引用原文依据",
        "constraints": ["片段里没有的就说「文档未提及」", "不编造"],
        "samples": [
            "片段：报销需 3 天内提交。问题：报销期限？",
            "片段：年假 5 天起。问题：病假几天？",
            "片段：加班需审批。问题：加班流程？",
        ],
    },
    "客户邮件": {
        "role": "你是项目经理，擅长写正式客户沟通邮件",
        "task": "根据场景写一封邮件",
        "format": "主题 + 正文 + 结尾署名",
        "constraints": ["语气专业克制", "不承诺未确认的日期"],
        "samples": [
            "要告知客户延期 2 周",
            "要请客户确认接口字段",
            "要回复客户的功能加塞请求",
        ],
    },
    "需求分类": {
        "role": "你是需求分析师",
        "task": "判断需求类型和优先级",
        "format": "类型｜优先级｜一句话理由",
        "constraints": ["优先级只有高/中/低", "不改写原需求"],
        "samples": [
            "系统要支持导出 Excel",
            "登录要加短信验证码",
            "界面按钮换成圆角",
        ],
    },
    "信息抽取": {
        "role": "你是信息抽取助手",
        "task": "从文本提取关键字段",
        "format": "JSON，字段 project / owner / deadline",
        "constraints": ["没提到的字段填 null", "不推测"],
        "samples": [
            "张三负责的 OA 项目下周三交付",
            "合同金额 50 万，乙方是李四公司",
            "需求评审会周五，参会人未定",
        ],
    },
    "进度分析": {
        "role": "你是项目管理助手，擅长进度分析",
        "task": "从任务列表找出延期风险点",
        "format": "风险点 + 原因 + 建议",
        "constraints": ["只指出有依赖或超期的任务", "不泛泛而谈"],
        "samples": [
            "接口依赖第三方，对方说下周才给",
            "5 个任务都完成了",
            "测试只安排了 1 天，但上次用了 3 天",
        ],
    },
    "复盘总结": {
        "role": "你是项目复盘引导师",
        "task": "把项目过程提炼成经验教训",
        "format": "做得好的 / 做得差的 / 下次改进，各 2 条",
        "constraints": ["基于事实不空谈", "改进项要具体"],
        "samples": [
            "需求变更 5 次，上线延期 2 周",
            "提前做了评审，上线一次通过",
            "沟通靠微信群，漏了 2 个需求",
        ],
    },
}


def main():
    print_header("Day4｜10 场景提示词批量练习")
    print(f"共 {len(SCENARIOS)} 个场景，每个测 3 个输入 = {len(SCENARIOS) * 3} 次调用")
    print("（真实模式下会产生 token 费用，先用 Mock 练手感）")
    print("⚠️ Mock 只保证流程跑通，不模拟 10 种场景的效果差异。")
    print("   要真正对比提示词好坏，请配 .env 密钥后切真实模式再跑。\n")

    for idx, (name, cfg) in enumerate(SCENARIOS.items(), 1):
        print("\n" + "#" * 60)
        print(f"#{idx}  场景：{name}")
        print("#" * 60)

        prompt = build_prompt(
            role=cfg["role"],
            task=cfg["task"],
            fmt=cfg["format"],
            constraints=cfg["constraints"],
            context="{输入}",  # 下面逐条替换
        )

        for i, sample in enumerate(cfg["samples"], 1):
            full_prompt = prompt.replace("{输入}", sample)
            result = chat(
                [
                    {"role": "system", "content": "你是项目管理助手"},
                    {"role": "user", "content": full_prompt},
                ],
                temperature=0.2,
                max_tokens=400,
            )
            print(f"\n--- 输入{i}：{sample}")
            print(f"助手: {result['content']}")

    print("\n" + "=" * 60)
    print("【练习】跑完后填这张表，练出「一眼看出提示词问题」的手感：")
    print("  场景 | 3次都稳定? | 格式对吗 | 要改哪里")
    print("  偏差→要素：语气→角色 / 答非所问→任务 / 格式乱→格式 / 编造→约束")
    print("=" * 60)


if __name__ == "__main__":
    main()
