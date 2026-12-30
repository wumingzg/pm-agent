"""
Agent 专用 LLM 适配器：在 llm_client 之上补 Function Calling（tool_calls）能力。

为什么单独写一个文件，而不改 llm_client.py？
  llm_client.chat() 被前 7 周十几个脚本调用，改签名/改 Mock 路由会牵一发动全身。
  单独加一层适配器，第 8~10 周 Agent 走这里，旧代码纹丝不动——这就是"开闭原则"在实操里的样子。

统一返回：
  {
    "content": 最终回答文本（要调工具时为空串）,
    "tool_calls": [{"id": ..., "type": "function", "function": {"name": ..., "arguments": "{...}"}}],
    "mode": "真实" / "Mock",
    "elapsed": 耗时,
    "prompt_tokens": ..., "completion_tokens": ...
  }
"""

import json
import time

import requests

import llm_client


def mode() -> str:
    return llm_client.mode()


def chat(
    messages: list[dict],
    tools: list[dict] | None = None,
    temperature: float = 0.2,
    max_tokens: int = 512,
) -> dict:
    """带工具定义的对话入口。tools 为 OpenAI tools 格式，None 表示不提供工具。"""
    start = time.perf_counter()
    tools = tools or []

    if llm_client._key_is_valid():
        # ---- 真实模式：标准 OpenAI 兼容 Function Calling ----
        body = {
            "model": llm_client.MODEL,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if tools:
            body["tools"] = tools
            body["tool_choice"] = "auto"

        resp = requests.post(
            f"{llm_client.BASE_URL}/chat/completions",
            headers={
                "Authorization": f"Bearer {llm_client.API_KEY}",
                "Content-Type": "application/json",
            },
            json=body,
            timeout=60,
        )
        resp.raise_for_status()
        data = resp.json()
        msg = data["choices"][0]["message"]
        usage = data.get("usage", {})
        return {
            "content": msg.get("content") or "",
            "tool_calls": msg.get("tool_calls") or [],
            "mode": "真实",
            "elapsed": time.perf_counter() - start,
            "prompt_tokens": usage.get("prompt_tokens", 0),
            "completion_tokens": usage.get("completion_tokens", 0),
        }

    # ---- Mock 模式：本地"假模型"，按上下文决定下一步 ----
    content, tool_calls = _mock_decide(messages, tools)
    flat = "".join(
        (m.get("content") or "") + json.dumps(m.get("tool_calls") or [], ensure_ascii=False)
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


def _make_call(name: str, arguments: dict, seq: int) -> dict:
    """造一个符合 OpenAI 协议的 tool_call 对象。"""
    return {
        "id": f"call_{seq}",
        "type": "function",
        "function": {
            "name": name,
            "arguments": json.dumps(arguments, ensure_ascii=False),
        },
    }


def _called_tools(messages: list[dict]) -> list[str]:
    """从标准消息里还原已调用过的工具名（不依赖额外字段，和真实模式同构）。"""
    id_to_name = {}
    for m in messages:
        if m["role"] == "assistant" and m.get("tool_calls"):
            for c in m["tool_calls"]:
                id_to_name[c["id"]] = c["function"]["name"]
    return [
        id_to_name.get(m.get("tool_call_id"), "")
        for m in messages
        if m["role"] == "tool"
    ]


def _tool_results(messages: list[dict]) -> list[dict]:
    """把 tool 消息里的 JSON 结果解析出来。"""
    out = []
    for m in messages:
        if m["role"] != "tool":
            continue
        try:
            out.append(json.loads(m["content"]))
        except (TypeError, json.JSONDecodeError):
            out.append({"summary": m.get("content", "")})
    return out


def _mock_decide(messages: list[dict], tools: list[dict]) -> tuple[str, list[dict]]:
    """Mock 假模型的决策：根据问题与已执行工具，产出 tool_calls 或最终回答。"""
    names = [t["function"]["name"] for t in tools]
    last_user = next(
        (m["content"] for m in reversed(messages) if m["role"] == "user"), ""
    )
    called = _called_tools(messages)
    seq = len(called) + 1

    def pick(*candidates: str) -> str | None:
        for c in candidates:
            if c in names and c not in called:
                return c
        return None

    # 第一步决策（还没调过任何工具）
    if not called:
        if ("项目信息" in last_user or "项目概况" in last_user
                or "项目章程" in last_user or "里程碑" in last_user
                or "工期" in last_user) and "get_project_info" in names:
            return "", [_make_call("get_project_info", {"project": "alpha"}, seq)]
        if ("知识库" in last_user or "文档" in last_user
                or "规范" in last_user or "怎么处理" in last_user) and "search_knowledge_base" in names:
            return "", [_make_call("search_knowledge_base", {"query": last_user}, seq)]
        if any(k in last_user for k in ("风险", "R00", "延期", "缺陷", "等级", "负责人", "阻断")):
            args = {}
            if "R001" in last_user:
                args["risk_id"] = "R001"
            elif "R003" in last_user:
                args["risk_id"] = "R003"
            if "高" in last_user and "风险" in last_user:
                args["level"] = "高"
            tool = pick("query_risks")
            if tool:
                return "", [_make_call(tool, args, seq)]
        # 没有匹配的工具，直接回答（演示"不该调工具时别调"）
        return "这个问题不需要调用工具，我直接回答：请提供具体项目或风险编号，我再去查台账。", []

    # 第二步决策：先查了项目信息，问题还涉及风险 → 再调查询风险工具（多轮串行）
    if ("get_project_info" in called and "query_risks" not in called
            and any(k in last_user for k in ("风险", "R00", "延期", "缺陷"))):
        tool = pick("query_risks")
        if tool:
            args = {"risk_id": "R001"} if "R001" in last_user else {}
            return "", [_make_call(tool, args, seq)]

    # 否则汇总工具结果，给出最终回答
    results = _tool_results(messages)
    summaries = [r.get("summary", "") for r in results if r.get("summary")]
    if not summaries:
        return "工具已执行，但没有返回可汇总的内容。", []
    used = list(dict.fromkeys(n for n in called if n))
    tail = f"（数据来源：{'、'.join(used)}）" if used else ""
    body = "根据工具查询结果：" + "；".join(summaries)
    if not body.endswith("。"):
        body += "。"
    return body + tail, []


if __name__ == "__main__":
    print("agent_llm.py 自检（无 key 走 Mock）")
    print("mode:", mode())
    r = chat(
        [{"role": "user", "content": "R001 风险等级是什么？"}],
        tools=[{
            "type": "function",
            "function": {
                "name": "query_risks",
                "description": "查询风险台账",
                "parameters": {"type": "object", "properties": {"risk_id": {"type": "string"}}},
            },
        }],
    )
    print("tool_calls:", json.dumps(r["tool_calls"], ensure_ascii=False))
    print("content:", r["content"])
