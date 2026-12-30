"""
第9周扩展 LLM 适配器：在第8周 agent_llm 之上支持四工具、并行调用与串行依赖。

真实模式：直接透传 agent_llm.chat()，一行不改老逻辑。
Mock 模式：按问题与已调用工具决定下一步，能产出多条 tool_calls（并行）或分轮调用（串行）。

为什么又加一层，而不是改 agent_llm.py？
  第8周 9 个脚本全走 agent_llm，改它的 Mock 路由会让第8周回归测试全部抖动。
  新增适配层，第8周零回归，第9周独立演进——和上周"不动 llm_client.py"是同一个套路。
"""

import agent_llm

DEFAULT_SYSTEM = """你是项目管理交付助手，可以调用工具查询风险台账、管理本地待办、生成通知草稿。
规则：
1. 涉及风险、待办、通知时，必须先调用对应工具，不要凭记忆回答。
2. 写操作（建待办、生成通知）只允许在已授权的情况下执行；被拒绝时如实说明。
3. 通知工具只生成草稿写入本地，绝不自动外发；回答中必须说明这一点。
4. 最终回答基于工具返回值，并标注数据来源；查不到就说查不到。
"""


def mode() -> str:
    return agent_llm.mode()


def chat(messages: list[dict], tools: list[dict] | None = None,
         temperature: float = 0.2, max_tokens: int = 512) -> dict:
    """真实模式透传；Mock 模式走扩展决策。"""
    if agent_llm.mode() == "真实":
        return agent_llm.chat(messages, tools=tools, temperature=temperature, max_tokens=max_tokens)

    import time
    start = time.perf_counter()
    content, tool_calls = _mock_decide_ext(messages, tools or [])
    flat = "".join(
        (m.get("content") or "") + agent_llm.json.dumps(m.get("tool_calls") or [], ensure_ascii=False)
        for m in messages
    )
    return {
        "content": content,
        "tool_calls": tool_calls,
        "mode": "Mock",
        "elapsed": time.perf_counter() - start,
        "prompt_tokens": int(len(flat) / 1.5),
        "completion_tokens": int(len(content) / 1.5),
    }


def _call(name: str, arguments: dict, seq: int) -> dict:
    return agent_llm._make_call(name, arguments, seq)


def _extract_title(question: str) -> str:
    """从自然语言里粗提待办标题（Mock 用，真实模式由模型自己抽）。"""
    for prefix in ("请新建待办：", "新建待办：", "建一条待办：", "创建待办：",
                   "请提取待办：", "提取待办：", "记下：", "新增待办："):
        if prefix in question:
            return question.split(prefix, 1)[1].split("，")[0].split("。")[0].strip()
    return question.replace("帮我建一条待办", "").replace("新建待办", "").strip("：: ，。")[:40] or "项目跟进事项"


def _guess_owner(question: str) -> str:
    for name in ("张三", "李四", "王五", "赵六"):
        if name in question:
            return name
    rid = next((r for r in ("R001", "R002", "R003", "R004") if r in question), "")
    return {"R002": "李四", "R003": "王五"}.get(rid, "张三")


def _mock_decide_ext(messages: list[dict], tools: list[dict]) -> tuple[str, list[dict]]:
    names = [t["function"]["name"] for t in tools]
    last_user = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
    called = agent_llm._called_tools(messages)
    results = agent_llm._tool_results(messages)
    seq = len(called) + 1

    def pick(*candidates: str) -> str | None:
        for c in candidates:
            if c in names and c not in called:
                return c
        return None

    risk_hit = any(k in last_user for k in ("风险", "R00", "延期", "缺陷", "阻断", "台账"))
    todo_read = any(k in last_user for k in ("有哪些待办", "列出待办", "待办清单", "查看待办", "看待办", "任务清单"))
    todo_write = any(k in last_user for k in ("建待办", "新建待办", "新增待办", "创建待办", "提取待办", "记下"))
    notify_hit = any(k in last_user for k in ("通知", "提醒", "同步给", "告知"))

    # 并行：一次请求里同时查风险和列待办
    if not called and risk_hit and todo_read:
        calls = []
        if "query_risks" in names:
            calls.append(_call("query_risks", {}, seq))
            seq += 1
        if "list_todos" in names:
            calls.append(_call("list_todos", {}, seq))
        if calls:
            return "", calls

    # 第一决策：单个工具
    if not called:
        if todo_write:
            tool = pick("create_todo")
            if tool:
                args = {"title": _extract_title(last_user), "owner": _guess_owner(last_user),
                        "priority": "高" if ("高" in last_user or "紧急" in last_user) else "中"}
                for rid in ("R001", "R002", "R003", "R004"):
                    if rid in last_user:
                        args["risk_id"] = rid
                return "", [_call(tool, args, seq)]
        if todo_read:
            tool = pick("list_todos")
            if tool:
                return "", [_call(tool, {}, seq)]
        if risk_hit:
            tool = pick("query_risks")
            if tool:
                args = {}
                for rid in ("R001", "R002", "R003", "R004"):
                    if rid in last_user:
                        args["risk_id"] = rid
                if ("高" in last_user and "风险" in last_user
                        and "若等级为高" not in last_user):
                    args["level"] = "高"
                return "", [_call(tool, args, seq)]
        if notify_hit:
            tool = pick("notify_owner")
            if tool:
                return "", [_call(tool, {"owner": _guess_owner(last_user),
                                         "message": last_user.strip()[:60]}, seq)]
        return "这个问题不需要调用工具，请提供具体风险编号或待办内容。", []

    # 条件链：查完风险，发现等级高且用户要求"若高就建待办" → 自己决定建待办
    if ("query_risks" in called and "create_todo" not in called
            and any(k in last_user for k in ("若等级为高", "高风险就", "若高风险"))):
        high = any("等级高" in r.get("summary", "") for r in results)
        if high:
            tool = pick("create_todo")
            if tool:
                risk = next((r.get("data", [{}])[0] for r in results
                             if r.get("tool") == "query_risks" and r.get("data")), {})
                return "", [_call(tool, {
                    "title": f"跟进 {risk.get('风险编号', '')}：{risk.get('风险描述', '')}",
                    "owner": risk.get("负责人", "张三"),
                    "risk_id": risk.get("风险编号", ""),
                    "priority": "高",
                }, seq)]

    # 串行：先建待办，再通知负责人（依赖上一步返回的 todo_id）
    if ("create_todo" in called and "notify_owner" not in called and notify_hit):
        tool = pick("notify_owner")
        if tool:
            todo = next((r.get("data") for r in results if r.get("tool") == "create_todo"
                         and isinstance(r.get("data"), dict)), None)
            tid = todo.get("id", "") if todo else ""
            msg = f"请跟进待办 {tid}「{todo['title']}」" if todo else "请跟进新建待办"
            return "", [_call(tool, {"owner": _guess_owner(last_user), "message": msg}, seq)]

    # 收尾：汇总所有工具结果
    summaries = [r.get("summary", "") for r in results if r.get("summary")]
    if not summaries:
        return "工具已执行，但没有返回可汇总的内容。", []
    used = list(dict.fromkeys(n for n in called if n))
    body = "根据工具执行结果：" + "；".join(summaries)
    if not body.endswith("。"):
        body += "。"
    return body + f"（数据来源：{'、'.join(used)}；通知仅写本地未外发）", []
