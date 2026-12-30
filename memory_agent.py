"""
第9周成品引擎：带记忆、路由、编排、写护栏的 Agent。

把第8周的 Agent 四层（模型适配 / 工具注册 / ReAct循环 / 结果回传）往工程化推 further：
  1. 短期记忆按轮次裁剪，长期记忆按 scope 注入 system
  2. 工具路由缩小候选集，省 token、降误调
  3. 同批无依赖并行、跨批有依赖串行
  4. 写操作默认关闭，显式 --allow-write 才放行，全程审计

第8周 agent_core.Agent 一行不改，旧脚本零回归。
"""

import json

import agent_llm_ext
import agent_tools_ext as ext
from memory import ConversationMemory, LongTermMemory
from orchestrator import ToolRouter, build_ext_registry, execute_batches


class MemoryAgent:
    def __init__(self, registry=None, memory: ConversationMemory | None = None,
                 long_term: LongTermMemory | None = None, router: ToolRouter | None = None,
                 llm=None, max_steps: int = 5, write_enabled: bool = False,
                 router_top_n: int | None = 3):
        self.registry = registry or build_ext_registry()
        self.memory = memory or ConversationMemory(system=agent_llm_ext.DEFAULT_SYSTEM)
        self.long_term = long_term or LongTermMemory()
        self.router = router or ToolRouter()
        self.llm = llm or agent_llm_ext
        self.max_steps = max_steps
        self.write_enabled = write_enabled
        self.router_top_n = router_top_n

    def _system_prompt(self, user: str) -> str:
        base = self.memory.system or agent_llm_ext.DEFAULT_SYSTEM
        facts = self.long_term.summary(scope=user)
        return (base + "\n" + facts) if facts else base

    def _run_one(self, call: dict, user: str, trace: list[dict]):
        name = call["function"]["name"]
        args = call["function"]["arguments"]

        # 写护栏集中在 Agent 层：工具函数不自己判权限，避免规则散落
        if ext.is_write_tool(name) and not self.write_enabled:
            res = {"ok": False, "tool": name, "data": None,
                   "summary": f"写操作「{name}」未授权；当前为只读模式，需显式开启写权限"}
            trace.append({"step": 0, "action": f"拦截 {name}({args})", "result": res})
            return res

        res = self.registry.call(name, args)
        trace.append({"step": 0, "action": f"调用 {name}({args})", "result": res})
        return res

    def run(self, question: str, user: str = "PMO", verbose: bool = False) -> dict:
        system = self._system_prompt(user)
        messages = (
            [{"role": "system", "content": system}]
            + self.memory.build_messages(include_system=False)
            + [{"role": "user", "content": question}]
        )
        trace = []
        total_prompt = 0
        total_completion = 0
        route_info = {}
        batches = []

        for step in range(1, self.max_steps + 1):
            if self.router_top_n:
                route_info = self.router.route(question, self.registry.schemas(),
                                               top_n=self.router_top_n)
                candidates = route_info["candidates"]
            else:
                candidates = self.registry.schemas()

            resp = self.llm.chat(messages, tools=candidates)
            total_prompt += resp.get("prompt_tokens", 0)
            total_completion += resp.get("completion_tokens", 0)
            calls = resp.get("tool_calls") or []

            if verbose:
                names = [c["function"]["name"] for c in calls]
                print(f"  [Step {step}] 候选={[s['function']['name'] for s in candidates]} → {names or '最终回答'}")

            if not calls:
                trace.append({"step": step, "action": "最终回答", "content": resp["content"]})
                self.memory.add_turn([
                    {"role": "user", "content": question},
                    {"role": "assistant", "content": resp["content"]},
                ])
                return self._pack("done", resp["content"], step, trace,
                                  total_prompt, total_completion, resp["mode"],
                                  route_info, batches)

            messages.append({"role": "assistant", "content": resp.get("content") or "",
                             "tool_calls": calls})
            exec_result = execute_batches(
                calls,
                run_one=lambda c: self._run_one(c, user, trace),
                verbose=verbose,
            )
            batches.extend(exec_result["batches"])
            for call, res in zip(calls, exec_result["results"]):
                messages.append({
                    "role": "tool",
                    "tool_call_id": call["id"],
                    "content": json.dumps(res, ensure_ascii=False),
                })

        answer = f"达到最大步数 {self.max_steps}，已停止以避免无限调用。"
        trace.append({"step": self.max_steps, "action": "最终回答", "content": answer})
        return self._pack("max_steps", answer, self.max_steps, trace,
                          total_prompt, total_completion, self.llm.mode(),
                          route_info, batches)

    @staticmethod
    def _pack(status, answer, steps, trace, p_tokens, c_tokens, mode,
              route_info, batches) -> dict:
        return {
            "status": status,
            "answer": answer,
            "steps": steps,
            "tool_calls": [t["action"] for t in trace if t["action"].startswith(("调用", "拦截"))],
            "trace": trace,
            "usage": {"prompt_tokens": p_tokens, "completion_tokens": c_tokens},
            "mode": mode,
            "routed_tools": [s["function"]["name"] for s in route_info.get("candidates", [])],
            "schema_tokens": route_info.get("chosen_tokens", 0),
            "batches": batches,
            "memory": {"turns": None},  # 由调用方填，避免在类内部耦合统计
        }


if __name__ == "__main__":
    print("memory_agent.py 自检（默认只读模式）")
    agent = MemoryAgent(write_enabled=False)
    r = agent.run("R001 风险等级是什么？", verbose=True)
    print("答:", r["answer"][:160])
    print("状态:", r["status"], "步数:", r["steps"], "路由:", r["routed_tools"])
