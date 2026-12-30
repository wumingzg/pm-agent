"""
第9周 Day3：固定编排（Workflow）vs 动态决策（Agent）。

同一个业务场景各跑一遍，用真实 trace 对比，不靠嘴说：
  场景：「R001 风险需要处理，若等级为高就建跟进待办并通知负责人」
"""

from memory import ConversationMemory
from memory_agent import MemoryAgent
from orchestrator import build_ext_registry
import agent_tools
import local_store

SCENARIO = "R001 风险需要处理，若等级为高就建跟进待办并通知负责人"


def run_workflow() -> dict:
    """固定编排：分支条件、步骤顺序全部写死在代码里。"""
    steps = []
    r = agent_tools.query_risks({"risk_id": "R001"})
    steps.append(("1. 查风险台账", r["summary"][:80]))
    risk = r["data"][0]
    if risk["等级"] != "高":
        steps.append(("2. 条件分支", "非高风险，结束"))
        return {"path": "Workflow", "steps": steps, "status": "done"}
    steps.append(("2. 条件分支", f"等级={risk['等级']}，进入建待办分支"))
    todo = local_store.add_todo(
        f"跟进 {risk['风险编号']}：{risk['风险描述']}",
        owner=risk["负责人"], risk_id=risk["风险编号"], priority="高", user="PMO")
    steps.append(("3. 建待办", todo["summary"]))
    note = local_store.notify(risk["负责人"], f"请跟进高风险 {risk['风险编号']}", user="PMO")
    steps.append(("4. 通知负责人", note["summary"]))
    return {"path": "Workflow", "steps": steps, "status": "done"}


def run_agent() -> dict:
    """动态决策：只给目标和工具，调用顺序由模型根据中间结果自己定。"""
    agent = MemoryAgent(
        registry=build_ext_registry(user="PMO"),
        memory=ConversationMemory(system="你是项目管理交付助手"),
        write_enabled=True, router_top_n=4,
    )
    r = agent.run(SCENARIO, verbose=True)
    return {"path": "Agent", "steps": [(t["action"], t.get("result", {}).get("summary", t.get("content", ""))[:80])
                                       for t in r["trace"]],
            "status": r["status"], "answer": r["answer"]}


def decision_matrix():
    print("\n【5 个场景怎么选】")
    cases = [
        ("员工报销审批（金额≤5000 直通，以上走总监）", "Workflow", "规则固定、需 100% 可审计"),
        ("客户现场风险处置（查台账+翻文档+定措施+通知）", "Agent", "信息来源不固定、路径随现场变化"),
        ("每日项目数据日报（固定 3 张表汇总发群）", "Workflow", "输入与输出格式都固定"),
        ("线上故障根因排查（日志/监控/工单交叉验证）", "Agent", "假设驱动，下一步取决于上一步发现"),
        ("合同初审（先查模板→抽条款→标风险→人工复核）", "混合", "前段固定编排，标风险环节交给 Agent"),
    ]
    print("  | 场景 | 选型 | 理由 |")
    print("  |---|---|---|")
    for s, choice, why in cases:
        print(f"  | {s} | {choice} | {why} |")


if __name__ == "__main__":
    local_store.reset_demo_data()
    print("场景：", SCENARIO)
    print("\n【路径 A：Workflow 固定编排】")
    wf = run_workflow()
    for name, detail in wf["steps"]:
        print(f"  {name} → {detail}")
    print("\n【路径 B：Agent 动态决策】")
    ag = run_agent()
    print("  答:", ag["answer"][:220])
    decision_matrix()
