"""
加载层：把"各种来源的文档"统一成 Document 对象。

为什么要单独一层：第5周代码直接读 .md 写死在 rag_core 里。
真实项目里文档来自 Word / Excel / PDF / 数据库 / 网页，
如果加载逻辑散落在各处，换一种格式就要改全链路。
抽成 loader 后，新增格式只加一个 load_xxx 函数，后面三层不用动。

Java 对照：DAO / 数据接入层，上游来源随便换，下游接口不变。
"""

from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Document:
    """统一文档结构。source=来源，text=正文，meta=元数据（权限隔离靠它）。"""

    text: str
    source: str
    meta: dict = field(default_factory=dict)


def load_markdown_dir(
    doc_dir: Path | str,
    project: str = "default",
    suffix: str = ".md",
) -> list[Document]:
    """读目录下所有指定后缀文件，返回 Document 列表。

    project 参数写进 meta，供第3天的权限隔离过滤用。
    """
    doc_dir = Path(doc_dir)
    if not doc_dir.exists():
        return []
    docs = []
    for path in sorted(doc_dir.glob(f"*{suffix}")):
        text = path.read_text(encoding="utf-8").strip()
        if text:
            docs.append(
                Document(
                    text=text,
                    source=path.name,
                    meta={"project": project, "type": "markdown"},
                )
            )
    return docs


if __name__ == "__main__":
    d = load_markdown_dir(Path(__file__).parent.parent / "sample_docs", project="alpha")
    print(f"加载到 {len(d)} 篇文档")
    for doc in d[:3]:
        print(f"  {doc.source} | meta={doc.meta} | {doc.text[:30]}...")
