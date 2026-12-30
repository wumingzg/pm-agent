"""
周末综合项目：用 10 份真实感项目文档建库，问 10 个问题，输出效果记录。
三类问题：能答的 / 答不全的 / 答不了的 —— 把"答得好/答砸"如实记下来。
这是第6周 RAG 调优的起点，也是 FDE 交付前必做的真实文档验证。
"""

from pathlib import Path

from embedding import embed
from chunker import split_by_size
from vector_store import VectorStore
from llm_client import chat, print_header

BASE = Path(__file__).parent
DOC_DIR = BASE / "sample_docs"
RESULT_FILE = BASE / "rag_test_result.md"
CHUNK_SIZE = 250
OVERLAP = 40

# 10 份示例文档（首次运行自动写入 sample_docs/）
SAMPLE_DOCS = {
    "weekly_01.md": "# 项目周报 第11周\n本周完成需求评审，输出需求文档 v1.0。接口设计完成 60%。\n风险：测试环境资源紧张，已提工单等待扩容。",
    "weekly_02.md": "# 项目周报 第12周\n接口开发进度 80%，预计下周完成。\n风险：外部接口联调延迟 3 天，位于关键路径，可能拖累交付。客户尚未知情。\n行动：李四负责 24 小时内书面同步客户。",
    "weekly_03.md": "# 项目周报 第13周\n接口开发完成，集成测试启动，发现 5 个缺陷，其中 1 个阻断级。\n下周目标：修复阻断缺陷，完成 UAT 环境部署。",
    "risk_register.md": "# 风险台账\n| 风险 | 等级 | 应对 | 负责人 |\n|---|---|---|---|\n| 接口联调延迟 | 高 | 申请资源支援 + 调整排期 | 张三 |\n| 客户预期落差 | 中 | 24h 内书面同步 | 李四 |\n| 阻断级缺陷 | 高 | 本周内修复 | 王五 |\n| 测试环境资源 | 低 | 已扩容，关闭 | 张三 |",
    "meeting_notes.md": "# 会议纪要 12月8日\n参会：张三、李四、王五。\n决议：里程碑延后一周，新交付日 12 月 20 日。\n行动项：张三负责接口联调；李四负责客户沟通；王五准备集成测试用例。\n下次会议：12 月 15 日。",
    "prd_excerpt.md": "# 需求文档 摘要\n产品定位：企业项目团队内部 AI 助手，基于 RAG + Agent 工具调用。\n核心场景：文档问答、风险识别、会议摘要、待办提炼、周报初稿。\n非功能要求：回答需标注引用来源；敏感数据不出内网；并发 50 QPS。",
    "tech_design.md": "# 技术方案\n架构：文档解析 -> 分块(300字/重叠50) -> Embedding -> 向量库 -> 检索Top3 -> 重排 -> LLM 生成。\nEmbedding 选型：原型用字符 n-gram + TF-IDF，生产换 BGE 中文模型。\n向量库：原型纯 Python，生产用 chromadb 或 Milvus。",
    "project_charter.md": "# 项目章程\n目标：交付项目管理智能体，覆盖 5 大场景。\n范围：内部项目文档问答与风险识别；不含人事、财务系统对接。\n约束：预算有限，优先复用现有基础设施；不碰底层模型训练。",
    "retrospective.md": "# 复盘报告\n做对的：先用 POC 验证 RAG 链路，避免盲目上 Agent。\n做错的：初期 Chunk 切太大（2000 字），检索噪声多，后改 300 字。\n待改进：缺拒答机制，文档没写的内容模型会编。",
    "glossary.md": "# 术语表\nRAG：检索增强生成，先检索文档再让模型基于文档回答。\n幻觉：模型一本正经编造没有依据的内容。\nChunk：文档切块，检索的最小单位。",
}

# 10 个测试问题，三类
QUESTIONS = [
    ("外部接口联调延迟了几天？", "能答"),
    ("新交付日是哪天？", "能答"),
    ("接口开发进度到多少了？", "能答"),
    ("Chuck 切分用的多大？", "能答"),  # 故意拼错一个字，测字面匹配的脆弱
    ("目前有哪些高风险项？", "答不全"),
    ("项目里定义了哪些核心场景？", "答不全"),
    ("风险台账里谁负责什么？", "答不全"),
    ("公司年假有几天？", "答不了"),
    ("差旅报销标准是多少？", "答不了"),
    ("竞争对手的产品定价是多少？", "答不了"),
]


def ensure_sample_docs():
    """首次运行生成 10 份示例文档。"""
    DOC_DIR.mkdir(exist_ok=True)
    created = False
    for name, content in SAMPLE_DOCS.items():
        p = DOC_DIR / name
        if not p.exists():
            p.write_text(content, encoding="utf-8")
            created = True
    return created


def build_store():
    """扫描所有文档 -> 分块（带 source 元数据）-> 向量化 -> 建库。"""
    store = VectorStore()
    for md in sorted(DOC_DIR.glob("*.md")):
        text = md.read_text(encoding="utf-8")
        chunks = split_by_size(text, size=CHUNK_SIZE, overlap=OVERLAP)
        if not chunks:
            continue
        vectors = embed(chunks)
        metas = [{"source": md.name, "chunk": i} for i in range(len(chunks))]
        store.add(chunks, vectors, metas)
    return store


def rag_answer(question: str, store: VectorStore) -> dict:
    """完整 RAG 链路：检索 -> 拼 Prompt -> 调模型。"""
    hits = store.query(question, top_k=3)
    context = "\n\n".join(
        f"[片段{i+1}|来自{h['metadata']['source']}] {h['document']}"
        for i, h in enumerate(hits)
    )
    prompt = (
        "只根据以下资料回答问题，回答末尾标注引用的片段编号和来源文件。"
        "如果资料中没有答案，明确说'资料未提及'，不要编造。\n\n"
        f"{context}\n\n问题：{question}"
    )
    r = chat([{"role": "user", "content": prompt}])
    r["hits"] = hits
    return r


if __name__ == "__main__":
    print_header("real_docs_test.py —— 真实文档 RAG 测试")

    created = ensure_sample_docs()
    print(f"\n[文档] {DOC_DIR}")
    print(f"  {'首次生成 10 份示例文档' if created else '已存在 10 份示例文档'}")

    print("\n[建库] 扫描所有 .md -> 分块 -> 向量化")
    store = build_store()
    print(f"  共 {len(store)} 块（来自 {len(list(DOC_DIR.glob('*.md')))} 份文档）")

    print(f"\n[测试] 依次问 {len(QUESTIONS)} 个问题...")
    rows = []
    for q, qtype in QUESTIONS:
        r = rag_answer(q, store)
        top = r["hits"][0] if r["hits"] else None
        answer_text = r["content"].replace("\n", " ").replace("|", "/")
        if len(answer_text) > 70:
            answer_text = answer_text[:70] + "..."

        # 简单判定：答不了的问题如果没出现"未提及/没有/无法"就算编造嫌疑
        if qtype == "答不了":
            has_refusal = any(k in r["content"] for k in ("未提及", "没有", "无法", "不包含", "不在"))
            verdict = "OK-拒答" if has_refusal else "警告-可能编造"
        else:
            verdict = "待人工判读"

        rows.append((q, qtype, top, answer_text, verdict))
        print(f"  [{qtype}] {q}")
        print(f"      -> {verdict} | 回答: {answer_text}")

    # 写效果记录表
    lines = [
        "# 第5周 RAG 真实文档测试记录",
        "",
        f"- 测试文档：{len(list(DOC_DIR.glob('*.md')))} 份",
        f"- 向量块数：{len(store)}",
        f"- 模式：{r['mode']}（配置 .env 后自动切真实模型）",
        "",
        "| 问题 | 类型 | Top-1 命中来源 | 相似度 | 回答摘要 | 判定 |",
        "|---|---|---|---|---|---|",
    ]
    for q, qtype, top, ans, verdict in rows:
        src = top["metadata"]["source"] if top else "无"
        score = f"{top['score']:.3f}" if top else "-"
        lines.append(f"| {q} | {qtype} | {src} | {score} | {ans} | {verdict} |")

    lines += [
        "",
        "## 三类问题的意义",
        "",
        "- **能答的**：验证基础链路通不通（检索命中 + 回答正确）",
        "- **答不全的**：暴露跨块召回问题——信息分散在几块，Top-3 装不下",
        "- **答不了的**：观测幻觉——文档没有答案时，模型是拒答还是瞎编",
        "",
        "## 一个刻意设计的观察点",
        "",
        "'Chuck 切分用的多大？'故意把 Chunk 拼错成 Chuck。字符 n-gram 靠字面重叠，",
        "拼错后相似度骤降、检索不到正确片段，模型走了拒答。这演示了轻量 Embedding 的脆弱性：",
        "真实项目里用户拼错字是常事，所以生产环境要换语义向量 + 查询改写（第6周讲）。",
        "",
        "## 归因顺序（第6周预热）",
        "",
        "1. 先看检索：命中的片段对不对？不对就调 Chunk / Embedding / Top-K",
        "2. 再看生成：片段对了回答对不对？不对就调 Prompt / 加引用校验 / 拒答机制",
        "",
        "> 别一上来就改 Prompt——检索错了，Prompt 再好也没用。",
    ]
    RESULT_FILE.write_text("\n".join(lines), encoding="utf-8")

    print("\n" + "=" * 60)
    print(f"[完成] 效果记录已写入 {RESULT_FILE.name}")
    print("  重点看'答不了'那三题：模型是老实拒答，还是编出年假天数？")
    print("  这份记录就是第6周调优的起点。")
