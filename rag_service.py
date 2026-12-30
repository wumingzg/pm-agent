"""
RAG 服务层：对外暴露 ask(query) 一个函数，为第11周 FastAPI 铺路。

设计要点（工程化的关键）：
  1. 无导入副作用：import 本模块不会建库、不会打印、不会调模型。
     建库延迟到第一次 ask()（懒加载单例）——否则每次 import 都建库，测试和生产都难受。
     这是第6周 guard_engine 踩过"导入就刷屏"的坑后定的规矩。
  2. 接口稳定：ask() 返回结构化 dict，以后 FastAPI 直接把它包成 JSON 响应。
  3. 权限、成本、引用都收在这一层，上层（API）不碰内部细节。

Java 对照：一个单例 @Service，lazy 初始化，暴露 business method。
以后 FastAPI 的 /ask 端点 = 三行：result = rag_service.ask(q, user); return result
"""

from rag_pkg import RAGPipeline, build_default

# 单例缓存：第一次 ask 时才建库
_PIPELINE: RAGPipeline | None = None

# 用户 → 可见项目（沿用 Day3，真实系统接登录态）
_USER_PROJECTS = {
    "张三": {"alpha"},
    "王五": {"beta"},
    "PMO": {"alpha", "beta"},
    "guest": set(),
}


def _get_pipeline() -> RAGPipeline:
    """懒加载：首次调用才建库，后续复用。"""
    global _PIPELINE
    if _PIPELINE is None:
        _PIPELINE = build_default()
    return _PIPELINE


def ask(query: str, user: str = "PMO", top_k: int = 3) -> dict:
    """统一问答入口。

    参数：
      query  - 用户问题
      user   - 用户名（决定可见项目权限）
      top_k  - 检索条数
    返回结构化 dict：
      {query, user, decision, answer, sources, top_score, usage, mode, error}
    """
    if not query or not query.strip():
        return _error("问题不能为空")

    try:
        p = _get_pipeline()
        projects = _USER_PROJECTS.get(user, set())

        # 权限过滤：有项目限制就按项目查，再合并排序（手写库单值 where 的限制）
        if projects:
            hits = []
            for proj in projects:
                hits.extend(p.ask(query, top_k=top_k, where={"project": proj})["hits"])
            hits.sort(key=lambda h: h["score"], reverse=True)
            hits = hits[:top_k]
            result = p.generator.generate(query, hits)
        else:
            # guest 或未知用户：无可见项目，检索 where 不可能命中 → 直接拒答
            result = {
                "decision": "拒答",
                "gate": "无权限",
                "answer": f"用户「{user}」没有可访问的知识库范围，请联系管理员开通权限。",
                "hits": [],
                "top_score": 0.0,
                "mode": "本地",
                "usage": {"prompt_tokens": 0, "completion_tokens": 0},
            }

        return {
            "query": query,
            "user": user,
            "decision": result["decision"],
            "answer": result["answer"],
            "sources": [
                {"source": h["source"], "chunk": h["chunk"], "score": h["score"]}
                for h in result["hits"]
            ],
            "top_score": result["top_score"],
            "usage": result["usage"],
            "mode": result["mode"],
            "error": None,
        }
    except Exception as e:
        return _error(f"服务内部错误：{type(e).__name__}: {e}")


def _error(msg: str) -> dict:
    """统一错误响应——以后 FastAPI 据此返回 4xx/5xx。"""
    return {
        "query": "", "user": "", "decision": "错误", "answer": msg,
        "sources": [], "top_score": 0.0,
        "usage": {"prompt_tokens": 0, "completion_tokens": 0},
        "mode": "本地", "error": msg,
    }


def health() -> dict:
    """健康检查端点（/health 用），不触发建库。"""
    return {"status": "ok", "pipeline_ready": _PIPELINE is not None}


if __name__ == "__main__":
    print("rag_service.py —— 服务层自检（直接运行才建库，import 不会）")
    print("health:", health())
    for q, u in [
        ("接口联调延迟了几天？", "PMO"),
        ("阻断级缺陷怎么处理？", "guest"),
        ("", "PMO"),
    ]:
        r = ask(q, user=u)
        print(f"\n[{u}] {q!r}")
        print(f"  decision={r['decision']} mode={r['mode']} error={r['error']}")
        print(f"  answer={r['answer'][:60]}")
    print("\nhealth after ask:", health())
