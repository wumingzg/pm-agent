"""
第7周 Day4：RAG 成本估算 + 缓存。

FDE 交付必答：这套系统跑一个月多少钱？客户最关心这个。
成本三要素：单次 token × 调用量 × 单价；缓存命中直接省掉模型调用。

单价用 DeepSeek 公开价做示例（价格会变，集中成一个常量，改一处即可）。
Mock 模式的 token 是粗估，真实模式用 API 返回的 usage 精确值——接口一致。
"""

from llm_client import chat, print_header

# DeepSeek 示例单价（元 / 百万 token），2026 参考价，实际以官网为准
PRICE_INPUT_PER_M = 1.0   # 输入
PRICE_OUTPUT_PER_M = 2.0  # 输出


def cost_of(usage: dict) -> float:
    """单次调用成本（元）。"""
    pin = usage.get("prompt_tokens", 0) / 1_000_000 * PRICE_INPUT_PER_M
    pout = usage.get("completion_tokens", 0) / 1_000_000 * PRICE_OUTPUT_PER_M
    return pin + pout


class AnswerCache:
    """极简问答缓存：命中直接返回，不调模型，成本为 0。

    真实系统用 Redis / 向量相似缓存；这里用精确问题做 key 演示原理。
    """

    def __init__(self):
        self.store: dict[str, dict] = {}
        self.hits = 0

    def get_or_answer(self, question: str, ask_fn) -> dict:
        if question in self.store:
            self.hits += 1
            r = dict(self.store[question])
            r["cached"] = True
            r["usage"] = {"prompt_tokens": 0, "completion_tokens": 0}
            return r
        r = ask_fn(question)
        self.store[question] = r
        r["cached"] = False
        return r


def main():
    print_header("day4_cost_estimator.py —— Token 计费 + 缓存")

    # 模拟一个 ask 函数（真实项目里换成 pipeline.ask）
    def ask_fn(q: str) -> dict:
        result = chat([{"role": "user", "content": q}])
        return {
            "question": q,
            "answer": result["content"],
            "usage": {
                "prompt_tokens": result["prompt_tokens"],
                "completion_tokens": result["completion_tokens"],
            },
            "mode": result["mode"],
        }

    questions = [
        "接口联调延迟了几天？",
        "新交付日是哪天？",
        "阻断级缺陷怎么处理？",
        "接口联调延迟了几天？",  # 重复 → 缓存命中
        "客户预期落差如何应对？",
        "新交付日是哪天？",      # 重复 → 缓存命中
    ]

    cache = AnswerCache()
    total_cost = 0.0
    total_tokens = 0
    print(f"\n【逐次调用】单价：输入 {PRICE_INPUT_PER_M}元/百万tok，输出 {PRICE_OUTPUT_PER_M}元/百万tok")
    for q in questions:
        r = cache.get_or_answer(q, ask_fn)
        c = cost_of(r["usage"])
        total_cost += c
        tok = r["usage"]["prompt_tokens"] + r["usage"]["completion_tokens"]
        total_tokens += tok
        tag = "缓存命中(0成本)" if r["cached"] else f"调用模型 {c:.6f}元"
        print(f"  {tag:<22} tok={tok:<5} | {q}")

    # 成本表
    calls = len(questions)
    real_calls = calls - cache.hits
    print("\n【成本表】")
    print(f"  总请求 {calls} 次，缓存命中 {cache.hits} 次，实际调用 {real_calls} 次（省 {cache.hits/calls:.0%}）")
    print(f"  本次 token 合计 ≈ {total_tokens}，成本 ≈ {total_cost:.6f} 元")
    est = total_cost / calls
    print(f"  单次问答均价 ≈ {est:.6f} 元")
    for n in [1_000, 10_000, 100_000]:
        print(f"    月调用 {n:>6} 次 → 约 {est*n:>8.3f} 元")

    print("\n" + "=" * 58)
    print("FDE 视角：客户问'多少钱'，你能给出量化答案 + 优化手段（缓存/缩短上下文/小模型）。")
    print(f"当前模式={cache.store[questions[0]]['mode']}；填 key 切真实后 token 精确、价格照算。")


if __name__ == "__main__":
    main()
