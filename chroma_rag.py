"""
chromadb 版本 RAG（可选升级）。
本机 Python 3.14 装 chromadb 失败，本脚本会优雅提示并退出，不影响主线。
装上了（pip install chromadb）就能跑，接口和手写的 mini_rag 一一对应。

目的：让你知道"手写版原理 → 生产库"怎么过渡，不是本周主线。
"""

from llm_client import chat, print_header

try:
    import chromadb
    HAS_CHROMA = True
except ImportError:
    HAS_CHROMA = False

from embedding import embed
from chunker import split_by_size

DEMO_DOC = """风险台账
高风险：外部接口联调延迟3天，位于关键路径。
中风险：客户尚未知情，需24小时内同步。

会议纪要
决定里程碑延后一周，新交付日12月20日。"""


def build_collection(client, doc_text: str):
    """和手写版 build_index 对应：建 Collection + 添加文档。"""
    collection = client.get_or_create_collection("pm_docs")
    chunks = split_by_size(doc_text, size=200, overlap=30)
    vectors = embed(chunks)
    collection.add(
        documents=chunks,
        embeddings=[v.tolist() for v in vectors],
        metadatas=[{"source": "demo"} for _ in chunks],
        ids=[f"chunk_{i}" for i in range(len(chunks))],
    )
    return collection


def answer(collection, question: str) -> str:
    """和手写版 answer 对应：query 检索 + 拼 Prompt + 调模型。"""
    q_vec = embed([question])[0]
    results = collection.query(
        query_embeddings=[q_vec.tolist()],
        n_results=3,
    )
    hits = results["documents"][0]
    context = "\n\n".join(f"[片段{i+1}] {c}" for i, c in enumerate(hits))
    prompt = (
        "只根据以下资料回答，标注引用片段编号。资料没有就说'资料未提及'。\n\n"
        f"{context}\n\n问题：{question}"
    )
    return chat([{"role": "user", "content": prompt}])["content"]


if __name__ == "__main__":
    print_header("chroma_rag.py —— chromadb 版本（可选）")

    if not HAS_CHROMA:
        print("\n[跳过] chromadb 未安装，本脚本不运行。")
        print("  这不影响本周主线——vector_store.py 是纯 Python 手写版，原理一样。")
        print("\n  想装的话（网络通畅时）：")
        print("    .venv/Scripts/python.exe -m pip install chromadb")
        print("  装完重新运行本脚本即可看到和 mini_rag 一样的效果。")
        print("\n  关键对照（面试讲）：")
        print("    Collection.add   ≈ 手写 VectorStore.add")
        print("    Collection.query ≈ 手写 VectorStore.query")
        print("    persist          ≈ 手写 VectorStore.save")
    else:
        client = chromadb.Client()
        collection = build_collection(client, DEMO_DOC)
        print(f"\n建库完成：Collection 'pm_docs' 共 {collection.count()} 条")
        q = "有哪些风险和里程碑变化？"
        print(f"\n【提问】{q}")
        print(f"【回答】\n{answer(collection, q)}")
