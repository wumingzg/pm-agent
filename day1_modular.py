"""
第7周 Day1：把 mini_rag 重构成分层结构。

对照第5周 mini_rag.py 的 100 行"全揉在一起"，
这里用 rag_pkg 四层实现同样的问答，展示模块化后的样子：
  - 每层可单独 import、单独测试
  - 换任一实现不动其它层
  - 上层只调 pipeline.build() / pipeline.ask()
"""

from rag_pkg import RAGPipeline, build_default
from rag_pkg.loader import load_markdown_dir
from rag_pkg.chunker import chunk_documents
from rag_pkg.retriever import Retriever
from rag_pkg.generator import Generator
from llm_client import print_header


def main():
    print_header("day1_modular.py —— RAG 分层重构演示")

    # ---- 逐层看一遍，理解每层干什么 ----
    print("\n【逐层拆解】")
    docs = load_markdown_dir("sample_docs", project="alpha")
    print(f"  ① loader  : {len(docs)} 篇文档 → Document 对象")
    chunks = chunk_documents(docs)
    print(f"  ② chunker : {len(chunks)} 个文本块（带 source + meta）")
    r = Retriever()
    r.add(chunks)
    print(f"  ③ retriever: 向量库入库 {len(r)} 块")
    g = Generator(threshold=0.20)
    print(f"  ④ generator: 置信度阈值 = {g.threshold}")

    # ---- 但日常使用不需要手动串，pipeline 一行搞定 ----
    print("\n【pipeline 一行建库，一行问答】")
    p = build_default()
    print(f"  build() 完成，库内 {len(p)} 块")

    questions = [
        ("接口联调延迟了几天？", None),
        ("新交付日是哪天？", None),
        ("公司年假有几天？", None),  # 知识库外 → 应拒答
    ]
    for q, where in questions:
        result = p.ask(q, where=where)
        print("\n" + "-" * 58)
        print(f"问：{q}")
        refs = [f"{h['source']}#{h['chunk']}" for h in result["hits"]]
        print(f"  决策：{result['decision']}（{result['gate']}） 最高相似度 {result['top_score']:.3f}")
        print(f"  引用：{refs}")
        print(f"  答：{result['answer']}")

    print("\n" + "=" * 58)
    print("模块化收益：换检索/换模型/改阈值，各改各的文件，互不影响。")
    print("对比第5周 mini_rag.py：同样的功能，从 100 行过程式 → 5 层对象式。")


if __name__ == "__main__":
    main()
