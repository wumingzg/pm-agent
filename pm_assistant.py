"""
周末综合项目｜项目管理助手专版。
把本周四件事串起来：人设(Day3) + 多轮(Day4) + 结构化(Day5) + 密钥安全(第2周)。

对应资料：FDE-第3周-周末-项目管理助手升级.md
面试讲法见该笔记第七节。

Java 对照：
  - route() 是一个简单的命令分发器，相当于 switch(input.split(" ")[0])
  - history 是客户端维护的会话状态 List<Message>
"""

from llm_client import chat, print_header

# 固定人设：所有指令共用，约束回答风格
SYSTEM_PROMPT = (
    "你是 PMP 认证的资深项目管理助手。"
    "回答简洁、分点、可执行，不说空话。"
    "记住用户前面提到的项目背景，后续回答要结合上下文。"
)

HELP_TEXT = """
可用指令：
  /风险 <描述>      识别项目风险，输出分等级清单
  /风险json <描述>  识别风险，输出结构化 JSON（可进系统）
  /周报 <要点>      生成结构化周报草稿
  /沟通 <场景>      给客户沟通话术建议
  /help             显示本帮助
  /待办  <事项>      给出项目待办清单，按优先级排序
  其他任意文本      按项目管理助手人设自由回答
  退出              结束对话
"""


def route(user_input: str) -> tuple[str, dict | None]:
    """
    命令路由：把用户输入转成发给模型的 user 消息和参数。
    返回 (实际发送的 user 内容, response_format 或 None)
    """
    text = user_input.strip()

    if text.startswith("/风险json"):
        return "分析以下项目风险，只输出 JSON：" + text[len("/风险json"):], {"type": "json_object"}
    if text.startswith("/风险"):
        return "识别以下情况的项目风险：" + text[len("/风险"):], None
    if text.startswith("/周报"):
        return "根据以下要点生成周报：" + text[len("/周报"):], None
    if text.startswith("/沟通"):
        return "客户沟通场景：" + text[len("/沟通"):], None
    return text, None


def main():
    print_header("周末综合｜项目管理助手专版")
    print("输入 /help 查看指令，输入“退出”结束。\n")
    print("建议测试剧本：")
    print("  /help")
    print("  /风险 项目要延期两周，客户还不知道")
    print("  那先跟谁沟通？          ← 测多轮是否记得上文")
    print("  /周报 本周完成需求评审、接口开发80%、发现2个阻塞")
    print("  /沟通 客户催进度，语气比较急")
    print("  /风险json 延期两周，客户未知情\n")

    history = [{"role": "system", "content": SYSTEM_PROMPT}]

    while True:
        user_input = input("你: ").strip()
        if user_input in ("退出", "exit", "quit", "q"):
            print("助手: 再见，项目顺利！")
            break
        if not user_input:
            continue

        # /help 本地处理，不消耗 token
        if user_input == "/help":
            print(HELP_TEXT)
            continue

        # 命令路由：得到实际发给模型的内容
        routed, response_format = route(user_input)

        # 多轮：追加本轮提问 → 发完整历史 → 追加回答
        history.append({"role": "user", "content": routed})
        result = chat(
            history,
            temperature=0.1 if response_format else 0.3,
            max_tokens=800,
            response_format=response_format,
        )
        answer = result["content"]
        history.append({"role": "assistant", "content": answer})

        print(f"\n助手: {answer}")
        print(
            f"[上下文] {len(history)} 条 | [模式] {result['mode']} | "
            f"[token] {result['prompt_tokens']}+{result['completion_tokens']}\n"
        )


if __name__ == "__main__":
    main()
