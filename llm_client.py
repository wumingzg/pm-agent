"""
公共 LLM 客户端：统一封装 Mock / 真实双模式。
所有本周代码都通过这里的 chat() 调模型，换厂商只改 BASE_URL / MODEL。

Java 对照：
  - 这个文件相当于一个 Spring 的 @Service 单例
  - chat() 是对外暴露的方法，内部根据配置路由到不同实现（策略模式）
  - API_KEY 从环境变量读，相当于 System.getenv()
"""

import os
import time
import json
from pathlib import Path

import requests
from dotenv import load_dotenv

# 自动加载项目根目录的 .env（等价于手动读配置文件）
load_dotenv()

# ---------- 配置：换厂商只改这两处 ----------
API_KEY = os.getenv("DEEPSEEK_API_KEY", "").strip()
BASE_URL = os.getenv(
    "DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1"
).rstrip("/")
MODEL = "deepseek-chat"


def _key_is_valid() -> bool:
    """判断密钥是否可用：非空、不是占位值。"""
    if not API_KEY:
        return False
    placeholders = ("sk-你的", "your", "填这里", "xxx")
    return not any(p.lower() in API_KEY.lower() for p in placeholders)


def mode() -> str:
    """返回当前模式，供各脚本打印。"""
    return "真实" if _key_is_valid() else "Mock"


# ---------- Mock 回答：没密钥也能跑通完整流程 ----------
def _mock_answer(messages: list[dict], temperature: float, want_json: bool) -> str:
    """
    根据 system 人设 + 最后一条 user 消息，返回一段像样的模拟回答。
    重点：system 不同 → 回答风格不同，这样 Day3 的对比实验才有意义。
    """
    system = next((m["content"] for m in messages if m["role"] == "system"), "")
    last_user = next(
        (m["content"] for m in reversed(messages) if m["role"] == "user"), ""
    )

    # 判断是不是"项目管理助手"人设
    is_pm = any(
        k in system for k in ("项目经理", "项目管理", "PMP", "风险", "专业")
    )

    # Query 改写（第6周 Day3）：指代消解，把追问补成独立问题。
    # 优先识别，避免改写任务的 prompt 被当成普通风险问题。
    if "改写成独立问题" in last_user or "补全指代词" in last_user:
        # 从 prompt 里抽出"追问：xxx"
        follow = last_user.split("追问：")[-1].split("\n")[0].strip() if "追问：" in last_user else last_user
        # 用历史里的主题替换指代词（Mock 里用固定主题演示）
        topic = "项目风险"
        replaced = follow
        for pronoun in ("它", "那个", "这个", "这块"):
            replaced = replaced.replace(pronoun, topic)
        return f"项目目前有哪些风险？{replaced}（已补全指代：「{topic}」）"

    # RAG 场景（第5周）：prompt 里有"只根据以下资料回答"就是 RAG 拼接的。
    # 优先识别，避免片段里出现"周报/风险"字样被下面的业务分支误判。
    # Mock 按"问题关键字是否在资料里"决定回答还是拒答，演示幻觉治理教学点。
    if "只根据以下资料回答" in last_user:
        # 抽出真正的问题（在最后一个"问题："后面）
        question = last_user.split("问题：")[-1].strip() if "问题：" in last_user else ""
        # 判断问题关键词是否出现在资料正文（去掉最前面的约束句）
        body = last_user.split("资料回答", 1)[-1]
        keyword_pool = (
            "联调", "延迟", "交付", "里程碑", "缺陷", "风险", "接口", "进度", "客户",
            "Chunk", "chunk", "切分", "分块", "架构", "技术", "向量", "检索", "文档",
            "会议", "纪要", "周报", "场景", "负责", "张三", "李四", "王五", "测试",
        )
        keywords = [w for w in keyword_pool if w in question]
        covered = [k for k in keywords if k in body]
        if not covered:
            # 资料里没有对应信息 -> 拒答（这就是 RAG 幻觉治理的期望行为）
            return "资料未提及这个问题的答案。根据提供的资料，我无法回答，不建议编造。"
        refs = "、".join(f"[片段{i+1}]" for i in range(min(3, max(1, len(covered)))))
        return (
            f"根据资料{refs}：{covered[0]}相关内容在资料中有记录。"
            f"具体来看，资料提到{'、'.join(covered)}等信息，"
            f"建议以原文片段为准核对细节。"
        )

    # 0) 第4周提示词技巧：CoT / few-shot 的差异化输出
    #    Mock 也要体现"提示词不同 → 输出不同"，对比实验才有意义
    if any(k in last_user for k in ("一步步思考", "逐步分析", "推理过程", "先分析再回答")):
        return (
            "【推理过程】\n"
            "步骤1：提取关键信息 —— 关键接口联调延迟 3 天，客户未知情。\n"
            "步骤2：对照判定标准 —— 影响关键路径且延期超过 1 周，命中「高」级；客户未知情属于沟通风险。\n"
            "步骤3：确定应对 —— 需先确认关键路径，再同步客户预期。\n"
            "【结论】\n"
            "风险等级：高。建议今日确认关键路径，24 小时内书面同步客户。"
        )
    if any(k in last_user for k in ("参考示例", "示例1", "按照示例", "示例格式")):
        return (
            "风险1：进度延期 | 等级：高 | 应对：重新确认关键路径\n"
            "风险2：客户预期失控 | 等级：中 | 应对：24 小时内书面同步"
        )

    # 1) 结构化输出优先
    if want_json:
        data = {
            "risk_level": "高",
            "risks": [
                {
                    "name": "进度延期",
                    "severity": "高",
                    "action": "重新确认关键路径，向资源方申请 1 名开发支援",
                    "owner": "项目经理",
                },
                {
                    "name": "客户预期失控",
                    "severity": "中",
                    "action": "24 小时内书面同步延期原因与新里程碑",
                    "owner": "项目经理",
                },
            ],
            "summary": "识别到 2 个风险，建议今日内启动沟通",
        }
        return json.dumps(data, ensure_ascii=False, indent=2)

    # 2) 周报（system 里定义了周报任务也要认，不能只看 user）
    if "周报" in last_user or "周报" in system:
        if is_pm:
            return (
                "【本周周报草稿】\n"
                "1. 完成情况：需求评审通过；接口开发完成 80%。\n"
                "2. 风险阻塞：存在 2 个阻塞项，依赖外部接口联调。\n"
                "3. 下周计划：完成接口开发，启动集成测试。\n"
                "4. 需协调事项：请资源方确认联调窗口。"
            )
        return "本周做了一些工作，下周继续推进。整体进展顺利，请放心。"

    # 3) 客户沟通（用完整短语匹配，避免约束里的"沟通"二字误触发）
    if "/沟通" in last_user or any(
        k in last_user for k in ("沟通话术", "怎么沟通", "怎么说", "沟通建议", "沟通场景", "客户催")
    ):
        if is_pm:
            return (
                "建议沟通话术（三步）：\n"
                "① 先共情：理解您对进度的关注，这个延期我们也在重点跟进。\n"
                "② 给事实：延期主因是外部接口联调晚了 3 天，我们已经调整排期。\n"
                "③ 给方案：新里程碑是 X 月 X 日，每周三书面同步进展，异常当天预警。"
            )
        return "您可以礼貌地跟客户解释一下情况，争取对方理解。"

    # 4) 风险识别
    if "风险" in last_user or "延期" in last_user:
        if is_pm:
            return (
                "识别到 2 个项目风险：\n"
                "1. 【高】进度风险：关键路径上的接口联调延迟，可能拖累整体交付 2 周。\n"
                "   建议：今日确认关键路径，申请资源支援。\n"
                "2. 【中】沟通风险：客户未知情，预期存在落差。\n"
                "   建议：24 小时内书面同步延期原因与新计划。"
            )
        return "项目延期可能有几个风险，比如进度、资源和沟通方面，建议加强管理。"

    # 5) 打招呼 / 自我介绍
    if any(k in last_user for k in ("你好", "你是谁", "hello", "hi")):
        if is_pm:
            return "你好，我是项目管理助手。我可以帮你识别风险、生成周报、设计客户沟通话术。直接说需求，或输入 /help 看指令。"
        return "你好！我是一个 AI 助手，有什么可以帮你的吗？"

    # 6) 兜底：结合人设给通用回答
    if is_pm:
        return (
            "从项目管理角度看，建议按三步处理：\n"
            "1. 明确目标与范围，避免需求蔓延。\n"
            "2. 拆解任务并指定责任人和时间点。\n"
            "3. 设置检查点，每周复盘风险与进展。"
        )
    return "这是一个通用回答。我理解你的问题，建议进一步明确背景和目标。"


# ---------- 对外方法 ----------
def chat(
    messages: list[dict],
    temperature: float = 0.3,
    max_tokens: int = 512,
    response_format: dict | None = None,
) -> dict:
    """
    统一对话入口。返回 dict：
      {
        "content": 回答正文,
        "mode": "真实" / "Mock",
        "elapsed": 耗时秒,
        "prompt_tokens": 输入 token,
        "completion_tokens": 输出 token
      }

    Java 对照：返回类型相当于一个 ChatResult DTO，
    调用方不用关心底层走的是真实服务还是 Mock。
    """
    start = time.perf_counter()
    want_json = bool(response_format)
    valid = _key_is_valid()

    if valid:
        # ---- 真实模式：POST 到大模型服务 ----
        body = {
            "model": MODEL,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if want_json:
            body["response_format"] = response_format

        headers = {
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json",
        }
        resp = requests.post(
            f"{BASE_URL}/chat/completions",
            headers=headers,
            json=body,
            timeout=60,
        )
        resp.raise_for_status()
        data = resp.json()
        content = data["choices"][0]["message"]["content"]
        usage = data.get("usage", {})
        result = {
            "content": content,
            "mode": "真实",
            "elapsed": time.perf_counter() - start,
            "prompt_tokens": usage.get("prompt_tokens", 0),
            "completion_tokens": usage.get("completion_tokens", 0),
        }
    else:
        # ---- Mock 模式：本地模拟，免网免 key ----
        # Mock 也模拟“prompt 里要求 JSON”的情况，让对比实验更贴近真实
        prompt_has_json = "json" in " ".join(
            m.get("content", "") for m in messages
        ).lower()
        content = _mock_answer(messages, temperature, want_json or prompt_has_json)
        # 粗算 token：中文约 1.5 字符/token（仅演示，不用于计费）
        flat = "".join(m.get("content", "") for m in messages)
        result = {
            "content": content,
            "mode": "Mock",
            "elapsed": time.perf_counter() - start,
            "prompt_tokens": int(len(flat) / 1.5),
            "completion_tokens": int(len(content) / 1.5),
        }

    return result


def print_header(title: str) -> None:
    """各脚本统一的标题打印，保持输出一致。"""
    print("=" * 60)
    print(title)
    print(f"当前模式：{mode()}" + ("（配置 .env 后自动切真实）" if mode() == "Mock" else ""))
    print("=" * 60)


if __name__ == "__main__":
    # 直接运行本文件可做连通性自检
    print_header("llm_client.py 自检")
    r = chat(
        [
            {"role": "system", "content": "你是项目管理助手"},
            {"role": "user", "content": "你好，你是谁？"},
        ]
    )
    print(r["content"])
    print(
        f"\n[模式] {r['mode']} | [耗时] {r['elapsed']:.3f}s | "
        f"[token] {r['prompt_tokens']}+{r['completion_tokens']}"
    )
