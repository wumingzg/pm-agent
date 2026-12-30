"""
第9周 Day4：Dify 可视化搭同款 Agent 的配置蓝图与手写对照。

按 Dify 官方文档口径（docs.dify.ai/zh/cloud/use-dify/nodes/agent）整理：
  策略 = 函数调用 / ReAct、最大迭代次数、TokenBufferMemory 记忆、工具描述与参数、输出变量。

说明：本脚本生成的是"对照配置清单"（dify_agent_blueprint.yaml），
不是可直接一键导入的 Dify DSL，避免把配置蓝图误当导出文件。
"""

from pathlib import Path

import agent_tools_ext as ext
from orchestrator import ToolRouter

BLUEPRINT = Path(__file__).parent / "dify_agent_blueprint.yaml"


def mapping_table():
    print("【手写 Agent ↔ Dify 配置逐项对照】")
    rows = [
        ("Agent 策略", "agent_llm_ext.chat() → tool_calls", "Agent 节点 → 策略：函数调用（或 ReAct）"),
        ("系统提示词", "DEFAULT_SYSTEM + 长期记忆摘要", "提示词 / Agent 指令（支持 Jinja2 引用上游变量）"),
        ("工具定义", "TOOL_SCHEMAS（JSON Schema）", "工具 → 自定义工具，填描述 + 参数 + 授权"),
        ("参数校验", "validate_arguments（四道关）", "工具参数配置 + 类型/枚举校验"),
        ("循环上限", "max_steps=5", "执行控制 → 最大迭代次数（简单 3~5）"),
        ("短期记忆", "ConversationMemory(token_budget)", "执行控制 → 记忆（TokenBufferMemory）"),
        ("工具路由", "ToolRouter.top_n", "Dify 无内置路由，靠工具分组/多 Agent 拆分"),
        ("并行/串行", "plan_batches + ThreadPoolExecutor", "工作流节点并行分支 / 顺序连线"),
        ("写护栏", "write_enabled + confirm", "外部工具权限最小化 + 人工确认节点"),
        ("可观测", "trace / usage / audit.jsonl", "输出变量：最终答案 / 工具输出 / 推理轨迹 / Agent 日志"),
    ]
    print("  | 能力 | 手写实现 | Dify 对应配置 |")
    print("  |---|---|---|")
    for a, b, c in rows:
        print(f"  | {a} | {b} | {c} |")


def build_yaml() -> str:
    tools = []
    for s in ext.TOOL_SCHEMAS:
        fn = s["function"]
        tools.append(f"  - name: {fn['name']}\n"
                     f"    description: {fn['description']}\n"
                     f"    required: {fn['parameters'].get('required', [])}\n"
                     f"    write_operation: {'true' if fn['name'] in ext.WRITE_TOOLS else 'false'}")
    return f"""# Dify 同款 Agent 对照配置清单（非可直接导入的 DSL）
# 依据：https://docs.dify.ai/zh/cloud/use-dify/nodes/agent
# 用途：照着在 Dify 网页端逐项配置，与手写 pm-agent 做对照
app:
  type: Chatflow / Agent
  name: 项目管理交付助手-第9周对照
agent_node:
  strategy: 函数调用          # 可选：函数调用 / 推理与行动(ReAct)
  model: 支持 Function Calling 的模型（如 DeepSeek / GPT 系列）
  instruction: |
    你是项目管理交付助手，可调用工具查询风险台账、管理本地待办、生成通知草稿。
    涉及风险、待办、通知时必须先调用工具；写操作需人工授权；通知仅生成草稿，不自动外发。
    最终回答基于工具返回值并标注数据来源。
  max_iterations: 5           # 对应手写 max_steps
  memory: TokenBufferMemory   # 对应 ConversationMemory；窗口越大 token 成本越高
  tools:
{chr(10).join(tools)}
workflow_suggestion: |
  开始 → 知识检索(可选) → Agent 节点 → 条件分支(是否含写操作) → 人工确认 → 结束
  Dify 无关键词工具路由；若工具继续增加，拆成多个 Agent 节点或独立应用
outputs:
  - text                      # 最终答案
  - tool_outputs              # 工具输出
  - reasoning_trace           # 推理轨迹
  - iteration_count           # 迭代次数
  - agent_logs                # Agent 日志
"""


def steps():
    print("\n【Dify 网页端 8 步操作（照着做）】")
    for i, s in enumerate([
        "打开 Dify 控制台 → 创建应用 → Chatflow（或 Agent）",
        "在画布加 Agent 节点：选「从空白开始」，策略选「函数调用」",
        "选支持 Function Calling 的模型，填入上方 instruction",
        "添加自定义工具：按 dify_agent_blueprint.yaml 逐个填 name / description / 参数",
        "执行控制：最大迭代次数设 5，记忆选 TokenBufferMemory 并设窗口",
        "预览里问「R001 风险等级是什么？」，看工具输出与推理轨迹",
        "再问「新建待办：联系接口负责人，并通知张三」，观察写操作是否有确认环节",
        "把预览截图与手写 trace 并排放进《三路线对比笔记》，为第 10 周选型做素材",
    ], 1):
        print(f"  {i}. {s}")


if __name__ == "__main__":
    mapping_table()
    BLUEPRINT.write_text(build_yaml(), encoding="utf-8")
    print(f"\n已生成对照配置清单：{BLUEPRINT.name}")
    steps()
