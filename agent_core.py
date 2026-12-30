"""
第8周 Agent 核心引擎：手写 ReAct / Function Calling 闭环。

不依赖任何 Agent 框架，把流程摊开在 100 行里，面试时能一行一行讲清楚：
  user 问题 → 模型决定调哪个工具 → 本地执行工具 → 结果回传模型 → 模型给最终回答

Java 对照：
  ToolRegistry ≈ Spring 的 Bean 容器（按名字注册、按名字取用）
  Agent.run()  ≈ 一个带循环和终止条件的工作流引擎
  tool_calls   ≈ 模型吐出的一段"待执行指令 JSON"，不是模型自己执行了代码
"""

import json

import agent_llm

DEFAULT_SYSTEM = """你是项目管理助手，可以调用工具查询真实数据。
规则：
1. 涉及风险台账、项目信息、知识库文档时，必须先调用对应工具，不要凭记忆回答。
2. 每次只根据当前需要调用工具，拿到结果后再决定下一步。
3. 最终回答必须基于工具返回值，并说明数据来源；查不到就说查不到。
"""


class ToolRegistry:
    """工具注册表：集中管理 Schema 与执行函数。"""

    def __init__(self):
        self._tools: dict[str, dict] = {}

    def register(self, name: str, description: str, parameters: dict,
                 func, required: list[str] | None = None,
                 enum_values: dict[str, list] | None = None) -> None:
        """注册一个工具。parameters 用 JSON Schema 写清每个字段。"""
        props = dict(parameters)
        for field, values in (enum_values or {}).items():
            if field in props:
                props[field] = {**props[field], "enum": values}
        self._tools[name] = {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": props,
                "required": required or [],
                "additionalProperties": False,
            },
            "func": func,
        }

    def schemas(self) -> list[dict]:
        """导出 OpenAI tools 格式，直接塞进请求体。"""
        return [{
            "type": "function",
            "function": {k: v for k, v in t.items() if k != "func"},
        } for t in self._tools.values()]

    def call(self, name: str, arguments: str | dict) -> dict:
        """执行工具：解析参数 → Schema 校验 → 调用 → 异常兜底。"""
        tool = self._tools.get(name)
        if not tool:
            return {"ok": False, "tool": name, "summary": f"未注册的工具：{name}"}
        try:
            args = json.loads(arguments) if isinstance(arguments, str) else (arguments or {})
            if not isinstance(args, dict):
                raise ValueError("arguments 必须是 JSON 对象")
        except (json.JSONDecodeError, ValueError) as e:
            return {"ok": False, "tool": name, "summary": f"模型输出的参数不是合法 JSON：{e}"}

        from agent_tools import validate_arguments
        err = validate_arguments(tool, args)
        if err:
            return {"ok": False, "tool": name, "summary": f"参数校验失败：{err}"}

        try:
            return tool["func"](args)
        except Exception as e:
            # 工具崩了不能让整个 Agent 崩，要把错误信息回传模型让它自己调整
            return {"ok": False, "tool": name,
                    "summary": f"工具执行异常：{type(e).__name__}: {e}"}


class Agent:
    """单 Agent ReAct 循环。"""

    def __init__(self, registry: ToolRegistry, system: str = DEFAULT_SYSTEM,
                 llm=None, max_steps: int = 5):
        self.registry = registry
        self.system = system
        self.llm = llm or agent_llm
        self.max_steps = max_steps

    def run(self, question: str, verbose: bool = False) -> dict:
        """跑一轮完整对话，返回结构化结果 + 逐步 trace。"""
        messages = [
            {"role": "system", "content": self.system},
            {"role": "user", "content": question},
        ]
        trace = []
        total_prompt = 0
        total_completion = 0

        for step in range(1, self.max_steps + 1):
            resp = self.llm.chat(messages, tools=self.registry.schemas())
            total_prompt += resp.get("prompt_tokens", 0)
            total_completion += resp.get("completion_tokens", 0)
            calls = resp.get("tool_calls") or []

            if verbose:
                print(f"  [Step {step}] mode={resp['mode']} tool_calls={len(calls)}")

            if not calls:
                trace.append({"step": step, "action": "最终回答", "content": resp["content"]})
                return {
                    "status": "done",
                    "answer": resp["content"],
                    "steps": step,
                    "tool_calls": [t["action"] for t in trace if t["action"].startswith("调用")],
                    "trace": trace,
                    "usage": {"prompt_tokens": total_prompt, "completion_tokens": total_completion},
                    "mode": resp["mode"],
                }

            # 把模型的"决策"写进消息历史（真实 API 要求 assistant 带 tool_calls）
            messages.append({
                "role": "assistant",
                "content": resp.get("content") or "",
                "tool_calls": calls,
            })

            for c in calls:
                name = c["function"]["name"]
                args = c["function"]["arguments"]
                result = self.registry.call(name, args)
                trace.append({
                    "step": step,
                    "action": f"调用 {name}({args})",
                    "result": result,
                })
                if verbose:
                    print(f"    → {name} ok={result['ok']} | {result['summary'][:70]}")
                # 工具的返回值作为 role=tool 消息喂回模型
                messages.append({
                    "role": "tool",
                    "tool_call_id": c["id"],
                    "content": json.dumps(result, ensure_ascii=False),
                })

        # 超过最大步数：必须给明确终止，不能无限循环烧钱
        return {
            "status": "max_steps",
            "answer": f"达到最大步数 {self.max_steps} 仍未得出最终答案，已停止以避免无限调用。",
            "steps": self.max_steps,
            "tool_calls": [t["action"] for t in trace if t["action"].startswith("调用")],
            "trace": trace,
            "usage": {"prompt_tokens": total_prompt, "completion_tokens": total_completion},
            "mode": self.llm.mode(),
        }


def build_default(max_steps: int = 5) -> Agent:
    """装配默认工具集，直接返回可用 Agent。"""
    from agent_tools import TOOL_FUNCS, TOOL_SCHEMAS

    reg = ToolRegistry()
    for schema in TOOL_SCHEMAS:
        fn = schema["function"]
        reg.register(
            name=fn["name"],
            description=fn["description"],
            parameters=fn["parameters"]["properties"],
            func=TOOL_FUNCS[fn["name"]],
            required=fn["parameters"].get("required", []),
        )
    return Agent(reg, max_steps=max_steps)


if __name__ == "__main__":
    print("agent_core.py 自检（导入不执行，直接运行才跑）")
    agent = build_default()
    r = agent.run("R001 风险等级是什么？", verbose=True)
    print("\n最终回答：", r["answer"])
    print("步数：", r["steps"], "工具调用：", r["tool_calls"])
