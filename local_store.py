"""
第9周 Day5：Agent 真读写本地数据文件。

第8周的工具全是只读；这周要建待办、发通知，就必须落盘。
三条工程底线（也是 FDE 客户现场最在意的三条）：
  1. 写前备份   —— 覆盖 todos.json 前先存 todos.json.bak，出事能回滚
  2. 原子写入   —— 先写 .tmp 再 replace，杜绝半截 JSON
  3. 全程审计   —— 每次写操作追加 audit.jsonl：谁、什么时候、改了什么、结果如何

通知只写本地 notifications.jsonl，不发任何外部消息（对外动作一律不自动执行）。
"""

import json
import time
import uuid
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"
TODOS_FILE = DATA_DIR / "todos.json"
NOTIFY_FILE = DATA_DIR / "notifications.jsonl"
AUDIT_FILE = DATA_DIR / "audit.jsonl"


def _atomic_write(path: Path, content: str, backup: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if backup and path.exists():
        path.replace(path.with_suffix(path.suffix + ".bak"))
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(content, encoding="utf-8")
    tmp.replace(path)


def audit(action: str, args: dict, result: dict, user: str = "PMO") -> None:
    """写操作审计，只追加不覆盖。"""
    record = {
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "user": user,
        "action": action,
        "args": args,
        "ok": result.get("ok", False),
        "summary": result.get("summary", ""),
    }
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with AUDIT_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def _load_todos() -> list[dict]:
    if not TODOS_FILE.exists():
        return []
    try:
        return json.loads(TODOS_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        # 主文件坏了就尝试从备份恢复，不让 Agent 直接崩
        bak = TODOS_FILE.with_suffix(".json.bak")
        return json.loads(bak.read_text(encoding="utf-8")) if bak.exists() else []


def add_todo(title: str, owner: str = "张三", risk_id: str = "",
             priority: str = "中", user: str = "PMO") -> dict:
    todos = _load_todos()
    item = {
        "id": "T" + str(len(todos) + 1).zfill(3),
        "title": title.strip(),
        "owner": owner,
        "risk_id": risk_id,
        "priority": priority,
        "status": "待办",
        "created_by": user,
        "created": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    todos.append(item)
    _atomic_write(TODOS_FILE, json.dumps(todos, ensure_ascii=False, indent=2), backup=True)
    result = {"ok": True, "tool": "create_todo", "data": item,
              "summary": f"已建待办 {item['id']}「{title}」，负责人 {owner}，优先级 {priority}"}
    audit("create_todo", {"title": title, "owner": owner, "risk_id": risk_id}, result, user)
    return result


def list_todos(status: str = "", owner: str = "") -> dict:
    todos = _load_todos()
    if status:
        todos = [t for t in todos if t["status"] == status]
    if owner:
        todos = [t for t in todos if t["owner"] == owner]
    if not todos:
        return {"ok": True, "tool": "list_todos", "data": [],
                "summary": "当前没有匹配的待办"}
    parts = [f"{t['id']}「{t['title']}」({t['status']}·{t['owner']})" for t in todos]
    return {"ok": True, "tool": "list_todos", "data": todos,
            "summary": f"查到 {len(todos)} 条待办：" + "；".join(parts)}


def toggle_todo(todo_id: str, user: str = "PMO") -> dict:
    todos = _load_todos()
    for t in todos:
        if t["id"] == todo_id:
            t["status"] = "完成" if t["status"] == "待办" else "待办"
            _atomic_write(TODOS_FILE, json.dumps(todos, ensure_ascii=False, indent=2), backup=True)
            result = {"ok": True, "tool": "toggle_todo", "data": t,
                      "summary": f"{todo_id} 已标记为{t['status']}"}
            audit("toggle_todo", {"todo_id": todo_id}, result, user)
            return result
    result = {"ok": False, "tool": "toggle_todo", "data": None,
              "summary": f"没找到待办 {todo_id}"}
    audit("toggle_todo", {"todo_id": todo_id}, result, user)
    return result


def notify(owner: str, message: str, channel: str = "local_log", user: str = "PMO") -> dict:
    """模拟通知：只追加本地日志，绝不自动发邮件/微信/钉钉。"""
    record = {
        "id": "N" + uuid.uuid4().hex[:6],
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "owner": owner,
        "message": message.strip(),
        "channel": channel,
        "created_by": user,
        "delivered": False,  # 明确标注未外发，客户现场最怕"悄悄发出去"
    }
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with NOTIFY_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    result = {"ok": True, "tool": "notify_owner", "data": record,
              "summary": f"已生成给 {owner} 的通知草稿 {record['id']}（仅写本地，未外发）：{message}"}
    audit("notify_owner", {"owner": owner, "message": message}, result, user)
    return result


def reset_demo_data() -> None:
    """清空演示数据，保证重复运行结果可复现。"""
    for p in (TODOS_FILE, NOTIFY_FILE, AUDIT_FILE,
              TODOS_FILE.with_suffix(".json.bak")):
        if p.exists():
            p.unlink()


if __name__ == "__main__":
    print("local_store.py 自检")
    reset_demo_data()
    print(add_todo("联系接口负责人确认联调时间", owner="张三", risk_id="R001")["summary"])
    print(add_todo("24小时内书面同步客户预期", owner="李四", risk_id="R002")["summary"])
    print(list_todos()["summary"])
    print(notify("张三", "R001 请今天下班前给排期", user="PMO")["summary"])
    print("备份存在:", TODOS_FILE.with_suffix(".json.bak").exists())
    print("审计条数:", len(AUDIT_FILE.read_text(encoding="utf-8").strip().splitlines()))
