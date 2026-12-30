"""
第9周 Day2/Day5：四工具扩展集（查 / 建 / 列 / 通知）。

第8周 agent_tools.py 三个工具全是只读，这里复用 query_risks 与 validate_arguments，
补上三个会改变本地状态的写/列工具，构成 FDE 现场最常见的"查→建→通知"闭环。

边界：
  - notify_owner 只写本地日志，delivered=False，绝不自动外发
  - 所有写操作由 MemoryAgent 的 write_enabled / confirm_write 护栏统一把关
  - 工具函数本身不判断权限，避免权限逻辑散落在每个工具里
"""

import agent_tools
import local_store

query_risks = agent_tools.query_risks

TOOL_SCHEMAS = [
    agent_tools.TOOL_SCHEMAS[0],  # query_risks，直接复用第8周
    {
        "type": "function",
        "function": {
            "name": "create_todo",
            "description": "新建一条待办并写入本地数据文件。用户要求创建、新增、记录、提取待办或跟进事项时调用。",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "待办内容，必填"},
                    "owner": {"type": "string", "description": "负责人，如 张三/李四/王五"},
                    "risk_id": {"type": "string", "description": "关联风险编号，如 R001"},
                    "priority": {"type": "string", "enum": ["高", "中", "低"], "description": "优先级"},
                },
                "required": ["title"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_todos",
            "description": "列出本地待办清单。可按状态和负责人过滤。用户问有哪些待办、任务清单、跟进事项时调用。",
            "parameters": {
                "type": "object",
                "properties": {
                    "status": {"type": "string", "enum": ["待办", "完成"], "description": "状态过滤"},
                    "owner": {"type": "string", "description": "负责人过滤"},
                },
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "notify_owner",
            "description": "给指定负责人生成一条通知草稿并写入本地通知日志（不会自动外发）。用户要求通知、提醒、同步给某人时调用。",
            "parameters": {
                "type": "object",
                "properties": {
                    "owner": {"type": "string", "description": "接收人，如 张三"},
                    "message": {"type": "string", "description": "通知内容，必填"},
                },
                "required": ["owner", "message"],
                "additionalProperties": False,
            },
        },
    },
]

TOOL_FUNCS = {
    "query_risks": query_risks,
    "create_todo": lambda a: local_store.add_todo(
        a["title"], a.get("owner", "张三"), a.get("risk_id", ""),
        a.get("priority", "中"), a.get("user", "PMO")),
    "list_todos": lambda a: local_store.list_todos(a.get("status", ""), a.get("owner", "")),
    "notify_owner": lambda a: local_store.notify(
        a["owner"], a["message"], user=a.get("user", "PMO")),
}

# 写操作集合：由 Agent 层统一把关，不在这里判断权限
WRITE_TOOLS = {"create_todo", "notify_owner"}

# 依赖关系：notify_owner 需要 create_todo 返回的新待办编号时，必须串行
# 其余组合无依赖，可放进同一批次并行执行
DEPENDENT_PAIRS = {("create_todo", "notify_owner")}

ROUTE_KEYWORDS = {
    "query_risks": ("风险", "R00", "延期", "缺陷", "等级", "阻断", "台账"),
    "create_todo": ("建待办", "新建待办", "新增待办", "创建待办", "提取待办", "加一条待办", "记下", "跟进事项"),
    "list_todos": ("待办", "任务清单", "有哪些任务", "跟进事项", "清单"),
    "notify_owner": ("通知", "提醒", "同步给", "发给", "告知"),
}


def is_write_tool(name: str) -> bool:
    return name in WRITE_TOOLS


if __name__ == "__main__":
    print("agent_tools_ext.py 自检")
    print("工具数:", len(TOOL_SCHEMAS))
    print("写工具:", sorted(WRITE_TOOLS))
    print("query_risks:", TOOL_FUNCS["query_risks"]({"risk_id": "R001"})["summary"][:80])
