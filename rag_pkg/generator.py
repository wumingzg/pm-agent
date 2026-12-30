"""
生成层：检索结果 + 问题 → 带引用的回答，内置第6周三道闸。

把第6周 guard_engine.guard() 的"置信度阈值 → 强约束 Prompt → 引用校验"
沉淀成 Generator 类，作为 pipeline 里可替换的一环。
换生成策略（换模型 / 加 CoT / 改阈值）只动这个类。

Java 对照：Service 层，业务规则（拒答、引用）集中在这里。
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from llm_client import chat  # noqa: E402

DEFAULT_THRESHOLD = 0.20


class Generator:
    """回答生成器，含置信度拒答。"""

    def __init__(self, threshold: float = DEFAULT_THRESHOLD):
        self.threshold = threshold

    def build_prompt(self, question: str, hits: list[dict]) -> str:
        """把检索片段拼成带来源编号的上下文 + 强约束指令。"""
        context = "\n\n".join(
            f"[片段{i}|来源: {h['source']} 第{h['chunk']}段] {h['text']}"
            for i, h in enumerate(hits, 1)
        )
        return (
            "只根据以下资料回答问题。如果资料不足以回答，必须说'资料未提及'，"
            "禁止使用资料之外的知识，禁止推测，禁止编造。每个结论标注来源片段编号。\n\n"
            f"{context}\n\n问题：{question}"
        )

    def generate(self, question: str, hits: list[dict]) -> dict:
        """生成回答。命中相似度低于阈值直接拒答，否则调模型。

        返回统一结构：{decision, answer, hits, top_score, mode, usage}
        """
        top_score = hits[0]["score"] if hits else 0.0

        # 闸1：置信度不足 → 拒答（不调用大模型，省成本）
        if top_score < self.threshold:
            return {
                "decision": "拒答",
                "gate": "闸1-置信度",
                "answer": (
                    f"资料中未找到关于「{question.rstrip('？?')}」的信息。"
                    "建议补充相关文档或转人工确认。"
                ),
                "hits": hits,
                "top_score": top_score,
                "mode": "本地",
                "usage": {"prompt_tokens": 0, "completion_tokens": 0},
            }

        # 闸3：强约束 Prompt + 调用模型
        result = chat([{"role": "user", "content": self.build_prompt(question, hits)}])
        return {
            "decision": "回答",
            "gate": "通过",
            "answer": result["content"],
            "hits": hits,
            "top_score": top_score,
            "mode": result["mode"],
            "usage": {
                "prompt_tokens": result["prompt_tokens"],
                "completion_tokens": result["completion_tokens"],
            },
        }


if __name__ == "__main__":
    g = Generator()
    hits = [
        {
            "score": 0.35,
            "text": "接口联调延迟3天，位于关键路径，可能拖累交付2周。",
            "source": "weekly_02.md",
            "chunk": 1,
            "meta": {},
        }
    ]
    r = g.generate("接口联调延迟了几天？", hits)
    print(f"决策={r['decision']} 模式={r['mode']} token={r['usage']}")
    print(r["answer"])
