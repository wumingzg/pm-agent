"""
第9周 Day1：Agent 记忆管理。

两层记忆：
  短期上下文（ConversationMemory）＝ 当前会话的消息窗口，按"轮次"裁剪，不破坏 tool 配对
  长期记忆（LongTermMemory）      ＝ 跨会话事实，落本地 JSON 文件，按 scope 隔离

为什么必须按"轮次"裁剪，而不是简单 messages[-N:]？
  第8周的 Function Calling 消息是成对出现的：
    assistant(tool_calls) + 若干条 role=tool（靠 tool_call_id 关联）
  直接切片可能把 role=tool 留下、把 assistant 切掉，真实 API 会直接报 400：
    "tool messages must follow an assistant message with tool_calls"

Java 对照：
  ConversationMemory ≈ 有界滑动窗口 + 消息完整性校验
  LongTermMemory     ≈ 本地轻量 KV 存储（带 scope 租户隔离）
"""

import json
import time
import uuid
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"
LONG_TERM_FILE = DATA_DIR / "long_term_memory.json"


def estimate_tokens(messages: list[dict]) -> int:
    """粗估 token：中文按 1 字≈1.5 token，英文按 4 字符≈1 token。"""
    total = 0
    for m in messages:
        text = (m.get("content") or "") + json.dumps(m.get("tool_calls") or [], ensure_ascii=False)
        total += int(len(text) / 1.5)
    return total


class ConversationMemory:
    """按轮次组织的短期记忆，裁剪时保证 assistant(tool_calls) 与 role=tool 不拆散。"""

    def __init__(self, system: str = "", max_turns: int = 8, token_budget: int = 1500):
        self.system = system
        self.max_turns = max_turns
        self.token_budget = token_budget
        self.turns: list[list[dict]] = []  # 每轮 = [user, assistant?, tool?...]

    def add_turn(self, messages: list[dict]) -> None:
        """追加一轮对话（不含 system）。"""
        if messages:
            self.turns.append(list(messages))
            self._trim()

    def _trim(self) -> None:
        # 先按轮数上限裁
        if len(self.turns) > self.max_turns:
            self.turns = self.turns[-self.max_turns:]
        # 再按 token 预算从最老的一轮开始丢，至少保留最近一轮
        while len(self.turns) > 1 and estimate_tokens(self.build_messages()) > self.token_budget:
            self.turns.pop(0)

    def build_messages(self, include_system: bool = True) -> list[dict]:
        out = [{"role": "system", "content": self.system}] if (include_system and self.system) else []
        for turn in self.turns:
            out.extend(turn)
        return out

    def clear(self) -> None:
        self.turns.clear()

    def stats(self) -> dict:
        msgs = self.build_messages()
        return {
            "turns": len(self.turns),
            "messages": len(msgs),
            "tokens": estimate_tokens(msgs),
            "budget": self.token_budget,
        }

    @staticmethod
    def check_integrity(messages: list[dict]) -> tuple[bool, str]:
        """校验消息配对：每个 role=tool 必须能找到前面 assistant 的对应 tool_call_id。"""
        known_ids = set()
        for m in messages:
            if m["role"] == "assistant" and m.get("tool_calls"):
                known_ids.update(c["id"] for c in m["tool_calls"])
            elif m["role"] == "tool":
                if m.get("tool_call_id") not in known_ids:
                    return False, f"孤立的 tool 消息：{m.get('tool_call_id')}"
        return True, "配对完整"


class LongTermMemory:
    """跨会话长期记忆：本地 JSON 持久化，scope 区分用户/项目可见范围。"""

    def __init__(self, path: Path = LONG_TERM_FILE):
        self.path = path
        self._items: list[dict] = []
        self._load()

    def _load(self) -> None:
        if self.path.exists():
            try:
                self._items = json.loads(self.path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                self._items = []
        else:
            self._items = []

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(self._items, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(self.path)  # 原子替换，避免半截文件

    def add(self, fact: str, scope: str = "global", tags: list[str] | None = None) -> dict:
        item = {
            "id": "mem_" + uuid.uuid4().hex[:8],
            "fact": fact.strip(),
            "scope": scope,
            "tags": tags or [],
            "created": time.strftime("%Y-%m-%d %H:%M:%S"),
            "hits": 0,
        }
        self._items.append(item)
        self._save()
        return item

    def search(self, keyword: str = "", scope: str | None = None) -> list[dict]:
        out = []
        for item in self._items:
            if scope and item["scope"] not in (scope, "global"):
                continue
            if keyword and keyword not in item["fact"] and not any(keyword in t for t in item["tags"]):
                continue
            item["hits"] += 1
            out.append(item)
        if keyword or scope:
            self._save()
        return out

    def forget(self, fact_id: str) -> bool:
        before = len(self._items)
        self._items = [i for i in self._items if i["id"] != fact_id]
        if len(self._items) != before:
            self._save()
            return True
        return False

    def all(self) -> list[dict]:
        return list(self._items)

    def summary(self, scope: str | None = None, max_items: int = 10) -> str:
        """生成可注入 system prompt 的长期记忆摘要。"""
        items = self.search(scope=scope)[:max_items]
        if not items:
            return ""
        return "【长期记忆】\n" + "\n".join(f"- {i['fact']}" for i in items) + "\n"


if __name__ == "__main__":
    print("memory.py 自检")
    mem = ConversationMemory(system="你是项目管理助手", max_turns=3, token_budget=400)
    for i in range(1, 6):
        mem.add_turn([
            {"role": "user", "content": f"第 {i} 轮：查询风险编号 R00{i} 的处理进展，请给出完整说明和响应时间。"},
            {"role": "assistant", "content": "", "tool_calls": [
                {"id": f"c{i}", "type": "function",
                 "function": {"name": "query_risks", "arguments": json.dumps({"risk_id": f"R00{i}"})}}
            ]},
            {"role": "tool", "tool_call_id": f"c{i}",
             "content": json.dumps({"ok": True, "summary": f"R00{i} 等级高，负责人张三"}, ensure_ascii=False)},
        ])
    ok, msg = ConversationMemory.check_integrity(mem.build_messages())
    print("裁剪后 stats:", mem.stats(), "完整性:", ok, msg)
    print("保留轮次:", [t[0]["content"][:12] for t in mem.turns])
