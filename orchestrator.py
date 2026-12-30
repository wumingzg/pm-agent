"""
第9周 Day2：工具路由 + 并行/串行编排。

工具多了以后，把全部 Schema 一股脑塞给模型有三个问题：
  1. Token 浪费（6 个工具 ≈ 800 token，每次请求都带）
  2. 选错工具概率上升（描述相近的"查待办"和"建待办"容易混）
  3. 权限面变大（不该给当前用户的写工具也暴露了）

做法：先路由缩小候选集，再按依赖关系分批：
  无依赖的调用 → 同一批并行
  有依赖的调用 → 下一批串行（等上一批结果）

Java 对照：
  ToolRouter   ≈ 按意图做服务发现 + 限流裁剪
  plan_batches ≈ DAG 拓扑分层（这里是简化版，只处理两工具依赖）
"""

import time
from concurrent.futures import ThreadPoolExecutor

import agent_tools_ext as ext
from agent_core import ToolRegistry


class ToolRouter:
    """关键词打分路由：把全量工具缩到 top_n 个候选。"""

    def __init__(self, keywords: dict[str, tuple[str, ...]] | None = None):
        self.keywords = keywords or ext.ROUTE_KEYWORDS

    @staticmethod
    def _token_estimate(schemas: list[dict]) -> int:
        import json
        return int(len(json.dumps(schemas, ensure_ascii=False)) / 1.5)

    def route(self, question: str, schemas: list[dict], top_n: int = 2) -> dict:
        scores = {}
        for s in schemas:
            name = s["function"]["name"]
            words = self.keywords.get(name, ())
            scores[name] = sum(1 for w in words if w in question)
        ranked = sorted(schemas, key=lambda s: -scores[s["function"]["name"]])
        # 命中 0 分时仍保留 top_n 个，避免漏掉模型需要的基础工具；但顺序把命中的排前面
        chosen = ranked[:top_n]
        all_tokens = self._token_estimate(schemas)
        chosen_tokens = self._token_estimate(chosen)
        return {
            "candidates": chosen,
            "scores": {s["function"]["name"]: scores[s["function"]["name"]] for s in ranked},
            "all_count": len(schemas),
            "chosen_count": len(chosen),
            "all_tokens": all_tokens,
            "chosen_tokens": chosen_tokens,
            "saved_tokens": all_tokens - chosen_tokens,
        }


def plan_batches(calls: list[dict]) -> list[list[int]]:
    """把 tool_calls 按依赖分成批次，返回每批在 calls 里的下标。"""
    names = [c["function"]["name"] for c in calls]
    done: list[int] = []
    batches: list[list[int]] = []
    pending = list(range(len(calls)))

    while pending:
        # 本批：既不与"已执行工具"依赖，也不与"本批已选工具"依赖
        ready = []
        for i in pending:
            conflict = any((names[j], names[i]) in ext.DEPENDENT_PAIRS
                           for j in done + ready)
            if not conflict:
                ready.append(i)
        if not ready:
            ready = pending[:1]  # 防死循环，理论上不会发生
        batches.append(ready)
        done.extend(ready)
        pending = [i for i in pending if i not in ready]
    return batches


def execute_batches(calls: list[dict], run_one, verbose: bool = False) -> dict:
    """按批次执行 tool_calls；同批并行、批间串行，结果保持原顺序。"""
    batches = plan_batches(calls)
    results: list[dict] = [None] * len(calls)
    batch_info = []
    wall_start = time.perf_counter()

    for b_idx, indices in enumerate(batches, 1):
        t0 = time.perf_counter()
        if len(indices) == 1:
            i = indices[0]
            results[i] = run_one(calls[i])
            mode = "串行（单调用）"
        else:
            with ThreadPoolExecutor(max_workers=len(indices)) as pool:
                futures = {i: pool.submit(run_one, calls[i]) for i in indices}
                for i, fut in futures.items():
                    results[i] = fut.result()
            mode = f"并行（{len(indices)} 个调用）"
        dt = time.perf_counter() - t0
        batch_info.append({
            "batch": b_idx,
            "mode": mode,
            "tools": [calls[i]["function"]["name"] for i in indices],
            "elapsed": round(dt, 4),
        })
        if verbose:
            print(f"  Batch {b_idx} · {mode} · {batch_info[-1]['tools']} · {dt:.4f}s")

    return {
        "results": results,
        "batches": batch_info,
        "batch_count": len(batches),
        "parallelizable": any(len(b) > 1 for b in batches),
        "elapsed": round(time.perf_counter() - wall_start, 4),
    }


def build_ext_registry(user: str = "PMO") -> ToolRegistry:
    """装配第9周四工具注册表。user 从外层注入，不暴露给 Schema 校验。"""
    reg = ToolRegistry()
    for s in ext.TOOL_SCHEMAS:
        fn = s["function"]
        name = fn["name"]
        base_func = ext.TOOL_FUNCS[name]

        def make_func(func, tool_name):
            def wrapped(args: dict) -> dict:
                # 审计用的 user 由运行时注入，模型无法伪造，也不占 Schema 字段
                return func({**args, "user": user}) if tool_name in ext.WRITE_TOOLS else func(args)
            return wrapped

        reg.register(name, fn["description"], fn["parameters"]["properties"],
                     func=make_func(base_func, name),
                     required=fn["parameters"].get("required", []))
    return reg


if __name__ == "__main__":
    print("orchestrator.py 自检")
    router = ToolRouter()
    r = router.route("同时查一下高风险和待办清单", ext.TOOL_SCHEMAS, top_n=2)
    print("路由候选:", [s["function"]["name"] for s in r["candidates"]])
    print("Schema token:", r["all_tokens"], "→", r["chosen_tokens"], f"省 {r['saved_tokens']}")
    print("批次规划（并行）:", plan_batches([
        {"function": {"name": "query_risks"}},
        {"function": {"name": "list_todos"}},
    ]))
    print("批次规划（串行依赖）:", plan_batches([
        {"function": {"name": "create_todo"}},
        {"function": {"name": "notify_owner"}},
    ]))
