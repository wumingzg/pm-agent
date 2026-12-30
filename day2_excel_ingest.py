"""
第7周 Day2：读一份 Excel 风险台账并入库问答。

演示真实项目最常见的场景：业务给的不是 md，是 Excel 台账。
流程：生成示例 xlsx → load_excel 读成 Document → pipeline 建库 → 提问。

名下如果没装 openpyxl，脚本会打印清晰安装提示（不会静默失败）。
"""

from pathlib import Path

from openpyxl import Workbook

from llm_client import print_header
from rag_pkg import load_excel, RAGPipeline

XLSX = Path(__file__).parent / "risk_register.xlsx"


def make_demo_xlsx(path: Path) -> None:
    """造一份示例风险台账（真实项目里这是业务给的）。"""
    wb = Workbook()
    ws = wb.active
    ws.title = "风险台账"
    ws.append(["风险编号", "风险描述", "等级", "影响", "应对措施", "负责人", "所属项目"])
    ws.append(["R001", "外部接口联调延迟3天", "高", "拖累整体交付2周", "申请资源支援+调整排期", "张三", "alpha"])
    ws.append(["R002", "客户预期存在落差", "中", "客户尚未知情", "24小时内书面同步", "李四", "alpha"])
    ws.append(["R003", "阻断级缺陷未修复", "高", "影响上线", "本周内修复并回归", "王五", "beta"])
    ws.append(["R004", "测试环境资源不足", "低", "已扩容解决", "关闭", "张三", "beta"])
    wb.save(path)


def main():
    print_header("day2_excel_ingest.py —— Excel 风险台账入库")

    if not XLSX.exists():
        make_demo_xlsx(XLSX)
        print(f"\n生成示例台账：{XLSX.name}")

    # 1) 读 Excel → Document
    docs = load_excel(XLSX, project="alpha")
    print(f"\n【读 Excel】{len(docs)} 行 → Document")
    for d in docs[:2]:
        print(f"  [{d.source}] {d.text}")

    # 2) 入库建 Pipeline
    p = RAGPipeline().build(docs, size=200, overlap=0)
    print(f"\n【建库】{len(p)} 块（每行一块，Excel 天然结构化）")

    # 3) 提问验证
    questions = [
        "R001 风险等级是什么？",
        "谁负责客户预期落差？",
        "阻断级缺陷的应对措施是什么？",
    ]
    for q in questions:
        r = p.ask(q)
        print("\n" + "-" * 58)
        print(f"问：{q}")
        print(f"  决策={r['decision']} top_score={r['top_score']:.3f}")
        print(f"  引用={[h['source'] for h in r['hits']]}")
        print(f"  答：{r['answer']}")

    print("\n" + "=" * 58)
    print("要点：Excel 每行是一条独立记录，按行切块比定长切更合理——")
    print("      不会把两条风险切到同一块里，检索命中更干净。")


if __name__ == "__main__":
    main()
