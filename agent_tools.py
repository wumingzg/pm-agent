"""
第8周 Agent 工具集：风险台账查询 / 项目信息 / 知识库问答。

三个工具都遵循同一约定：
  1. 入参是一个 dict（由模型输出 JSON 解析而来）
  2. 返回统一结构 {ok, tool, summary, data}，方便 Agent 拼回消息和生成回答
  3. 只读、无副作用、异常不往外抛（工具失败要变成一条 tool 消息喂回模型）

其中 search_knowledge_base 直接调第7周封好的 rag_service.ask()——
RAG 至此正式成为 Agent 的一个工具，前两周的工程化没白做。
"""

import json
from pathlib import Path

from openpyxl import load_workbook

import rag_service

XLSX = Path(__file__).parent / "risk_register.xlsx"

# 项目基础信息（真实项目里应来自项目管理系统或数据库）
PROJECTS = {
    "alpha": {
        "name": "项目管理智能体 · alpha 期",
        "goal": "交付内部项目文档问答与风险识别，覆盖 5 大场景",
        "milestone": "接口联调 → 集成测试 → 客户验收",
        "owner": "张三",
        "budget": "有限预算，优先复用现有基础设施",
    },
    "beta": {
        "name": "项目管理智能体 · beta 期",
        "goal": "补齐阻断级缺陷修复与上线回归",
        "milestone": "缺陷修复 → 回归测试 → 上线",
        "owner": "王五",
        "budget": "沿用 alpha 期基础设施",
    },
}

# 台账兜底数据（xlsx 不存在时用，保证任何环境都能跑）
FALLBACK_RISKS = [
    {"风险编号": "R001", "风险描述": "外部接口联调延迟3天", "等级": "高",
     "影响": "拖累整体交付2周", "应对措施": "申请资源支援+调整排期", "负责人": "张三", "所属项目": "alpha"},
    {"风险编号": "R002", "风险描述": "客户预期存在落差", "等级": "中",
     "影响": "客户尚未知情", "应对措施": "24小时内书面同步", "负责人": "李四", "所属项目": "alpha"},
    {"风险编号": "R003", "风险描述": "阻断级缺陷未修复", "等级": "高",
     "影响": "影响上线", "应对措施": "本周内修复并回归", "负责人": "王五", "所属项目": "beta"},
    {"风险编号": "R004", "风险描述": "测试环境资源不足", "等级": "低",
     "影响": "已扩容解决", "应对措施": "关闭", "负责人": "张三", "所属项目": "beta"},
]


def _load_risks() -> list[dict]:
    """读第7周生成的 Excel 风险台账；缺文件就退回内置同结构数据。"""
    if not XLSX.exists():
        return FALLBACK_RISKS
    wb = load_workbook(XLSX, data_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    if len(rows) < 2:
        return FALLBACK_RISKS
    headers = [str(h) for h in rows[0]]
    return [dict(zip(headers, [str(v) if v is not None else "" for v in row]))
            for row in rows[1:] if any(row)]


def query_risks(args: dict) -> dict:
    """按编号 / 等级 / 项目过滤风险台账。"""
    risks = _load_risks()
    rid = args.get("risk_id")
    level = args.get("level")
    project = args.get("project")
    if rid:
        risks = [r for r in risks if r.get("风险编号") == rid]
    if level:
        risks = [r for r in risks if r.get("等级") == level]
    if project:
        risks = [r for r in risks if r.get("所属项目") == project]

    if not risks:
        return {"ok": True, "tool": "query_risks", "data": [],
                "summary": "没有匹配的风险记录"}

    # 用一句话概括，方便模型拼进最终回答
    parts = [
        f"{r.get('风险编号')}「{r.get('风险描述')}」等级{r.get('等级')}，"
        f"负责人{r.get('负责人')}，应对：{r.get('应对措施')}"
        for r in risks
    ]
    return {
        "ok": True,
        "tool": "query_risks",
        "data": risks,
        "summary": f"查到 {len(risks)} 条风险：" + "；".join(parts),
    }


def get_project_info(args: dict) -> dict:
    """查项目基础信息（章程级内容）。"""
    project = args.get("project", "alpha")
    info = PROJECTS.get(project)
    if not info:
        return {"ok": False, "tool": "get_project_info", "data": None,
                "summary": f"没有项目「{project}」的信息"}
    summary = (
        f"项目「{info['name']}」目标：{info['goal']}，"
        f"里程碑：{info['milestone']}，负责人：{info['owner']}"
    )
    return {"ok": True, "tool": "get_project_info", "data": {"project": project, **info},
            "summary": summary}


def search_knowledge_base(args: dict) -> dict:
    """查知识库：直接复用第7周 rag_service.ask()，带权限与引用溯源。"""
    result = rag_service.ask(args.get("query", ""), user=args.get("user", "PMO"))
    if result["decision"] == "回答":
        summary = f"知识库回答：{result['answer']}（引用 {len(result['sources'])} 处）"
    else:
        summary = f"知识库{result['decision']}：{result['answer']}"
    return {
        "ok": result["error"] is None,
        "tool": "search_knowledge_base",
        "data": result,
        "summary": summary,
    }


# ---------- OpenAI 工具 Schema（第8周 Day3 的重点） ----------
TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "query_risks",
            "description": "查询项目风险台账。可按风险编号、等级、所属项目过滤。用户问具体风险、等级、应对措施、负责人时调用。",
            "parameters": {
                "type": "object",
                "properties": {
                    "risk_id": {"type": "string", "description": "风险编号，如 R001、R003"},
                    "level": {"type": "string", "enum": ["高", "中", "低"], "description": "风险等级"},
                    "project": {"type": "string", "enum": ["alpha", "beta"], "description": "所属项目"},
                },
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_project_info",
            "description": "查询项目基本信息：目标、范围、里程碑、负责人。用户问项目概况或章程时调用。",
            "parameters": {
                "type": "object",
                "properties": {
                    "project": {
                        "type": "string",
                        "enum": ["alpha", "beta"],
                        "description": "项目代号，默认 alpha",
                    },
                },
                "required": ["project"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_knowledge_base",
            "description": "在项目知识库中检索文档并回答（带引用与权限控制）。用户问文档内容、制度规范、技术细节时调用。",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "要检索的问题原文"},
                    "user": {"type": "string", "description": "提问用户，决定可见项目权限，默认 PMO"},
                },
                "required": ["query"],
                "additionalProperties": False,
            },
        },
    },
]

TOOL_FUNCS = {
    "query_risks": query_risks,
    "get_project_info": get_project_info,
    "search_knowledge_base": search_knowledge_base,
}


def validate_arguments(schema: dict, args: dict) -> str | None:
    """极简 Schema 校验：必填、类型、枚举、未知参数。返回错误信息或 None。"""
    params = schema.get("parameters", {})
    props = params.get("properties", {})
    required = params.get("required", [])
    for key in required:
        if key not in args:
            return f"缺少必填参数：{key}"
    if params.get("additionalProperties") is False:
        unknown = set(args) - set(props)
        if unknown:
            return f"未知参数：{', '.join(sorted(unknown))}"
    type_map = {"string": str, "integer": int, "number": (int, float), "boolean": bool}
    for key, val in args.items():
        spec = props.get(key, {})
        expected = type_map.get(spec.get("type"))
        if expected and not isinstance(val, expected):
            return f"参数 {key} 类型错误：期望 {spec['type']}，实际 {type(val).__name__}"
        if "enum" in spec and val not in spec["enum"]:
            return f"参数 {key} 取值不在允许范围：{spec['enum']}"
    return None


if __name__ == "__main__":
    print("agent_tools.py 自检")
    for name, args in [
        ("query_risks", {"risk_id": "R001"}),
        ("get_project_info", {"project": "alpha"}),
        ("search_knowledge_base", {"query": "接口联调延迟了几天？"}),
    ]:
        r = TOOL_FUNCS[name](args)
        print(f"\n[{name}] ok={r['ok']}")
        print("  summary:", r["summary"][:120])
    print("\nSchema 校验测试：")
    schema = TOOL_SCHEMAS[0]["function"]
    print("  合法:", validate_arguments(schema, {"risk_id": "R001", "level": "高"}))
    print("  非法枚举:", validate_arguments(schema, {"level": "紧急"}))
