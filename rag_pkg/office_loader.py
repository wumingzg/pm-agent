"""
Office 文档加载：Excel / Word → Document。真实项目里最常见的两类格式。

依赖策略（工程化要点）：
  openpyxl / python-docx 装上就走真解析；
  没装不报错，给清晰提示——这就是第5周 chromadb 装不上时的"优雅降级"经验。

Excel 台账的特殊处理：按行转文本，关键信息不丢。
  一行 = 一条 Document，表头拼进正文（否则"接口联调延迟"脱离表头看不出是哪一列）。

Java 对照：多种 DataSource 实现同一个 Loader 接口。
"""

from pathlib import Path

from .loader import Document


def load_excel(
    path: Path | str,
    project: str = "default",
    sheet: int | str = 0,
) -> list[Document]:
    """读 Excel，每个非空行转成一个 Document。

    行内容拼成"列名：值；列名：值"，保留语义。
    """
    try:
        from openpyxl import load_workbook
    except ImportError as e:
        raise RuntimeError("读 Excel 需要 openpyxl：pip install openpyxl") from e

    wb = load_workbook(path, read_only=True, data_only=True)
    ws = wb[sheet] if isinstance(sheet, str) else wb.worksheets[sheet]
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return []

    headers = [str(c).strip() if c is not None else "" for c in rows[0]]
    docs: list[Document] = []
    for idx, row in enumerate(rows[1:], start=1):
        cells = ["" if c is None else str(c).strip() for c in row]
        if not any(cells):
            continue
        # 表头 + 值 拼成可读文本，空值列跳过
        parts = [f"{h}：{v}" for h, v in zip(headers, cells) if h and v]
        text = "；".join(parts)
        docs.append(
            Document(
                text=text,
                source=f"{Path(path).name}#行{idx}",
                meta={"project": project, "type": "excel", "row": idx},
            )
        )
    wb.close()
    return docs


def load_word(path: Path | str, project: str = "default") -> list[Document]:
    """读 Word 段落 + 表格，全文作为一个 Document（保留段落结构）。"""
    try:
        from docx import Document as DocxDocument
    except ImportError as e:
        raise RuntimeError("读 Word 需要 python-docx：pip install python-docx") from e

    doc = DocxDocument(str(path))
    lines = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
    for table in doc.tables:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells]
            if any(cells):
                lines.append(" | ".join(cells))
    return [
        Document(
            text="\n".join(lines),
            source=Path(path).name,
            meta={"project": project, "type": "word"},
        )
    ]


def load_any(path: Path | str, project: str = "default") -> list[Document]:
    """按后缀自动分发：统一入口，调用方不用判断格式。"""
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix in (".xlsx", ".xlsm"):
        return load_excel(path, project=project)
    if suffix == ".docx":
        return load_word(path, project=project)
    if suffix == ".md":
        return [
            Document(
                text=path.read_text(encoding="utf-8").strip(),
                source=path.name,
                meta={"project": project, "type": "markdown"},
            )
        ]
    raise ValueError(f"不支持的格式：{suffix}")


if __name__ == "__main__":
    p = Path(__file__).parent.parent / "risk_register.xlsx"
    if p.exists():
        docs = load_excel(p, project="alpha")
        print(f"Excel 读入 {len(docs)} 行")
        for d in docs[:3]:
            print(f"  [{d.source}] {d.text}")
    else:
        print("还没有 risk_register.xlsx，先跑 day2_excel_ingest.py 生成")
