# pm-agent

> FDE 转行作品集仓库。第 1 周起步：Java 视角学 Python + 第一个小程序。

项目管理智能体（Project Management Agent）的演进仓库，从 Python 基础一路搭到可交付的 AI 作品集。

## 当前进度

- [x] 第 1 周：Python 语法速成 + 命令行待办管理器
- [x] 第 2 周：HTTP/JSON/文件/日志 + 周报关键词统计工具
- [x] 第 3 周：大模型 API + 项目管理助手专版（人设 / 多轮 / 结构化输出）
- [x] 第 4 周：提示词工程 + 周报生成器（**阶段 1 收官**）
- [x] 第 5 周：RAG 原理 + 手写全链路 + 真实文档测试（**阶段 2 开局**）
- [x] 第 6 周：RAG 调优（召回分析 / 混合检索 / Query改写 / 引用溯源 / 幻觉治理 / 50条评测）
- [x] 第 7 周：RAG 项目化（分层重构 / 复杂文档 / 权限隔离 / 成本估算 / 服务封装）（**阶段 2 收官**）
- [x] 第 8 周：Agent 原理（ReAct / Function Calling / 工具 Schema / 单工具与多轮调用 / 三工具初版）（**阶段 3 开局**）
- [x] 第 9 周：Agent 工程化（记忆管理 / 四工具路由与并行串行编排 / 工作流 vs Agent / Dify 对照 / 真读写本地文件 + 写护栏）

## 文件说明

| 文件 | 用途 | 对应资料 |
|---|---|---|
| `day1_syntax.py` | Java 对照的 Python 语法示例，9 段可运行 | 第1周 Day3-4 |
| `todo.py` | 命令行待办管理器（增删改查） | 第1周 Day5 |
| `day3_http.py` | HTTP GET/POST，Mock/真实双模式，读 .env 密钥 | 第2周 Day1+Day4 |
| `json_demo.py` | JSON loads/dumps、嵌套取值、提取风险项 | 第2周 Day2 |
| `file_demo.py` | 文件读写、with、utf-8、词频统计 | 第2周 Day3 |
| `weekly_report_stats.py` | 综合项目：周报风险词频统计（含日志+异常处理）| 第2周 周末 |
| `llm_client.py` | 公共 LLM 客户端，Mock/真实双模式，换厂商只改 BASE_URL | 第3周 Day1-2 |
| `day5_llm.py` | 单次调用：请求体 / 耗时 / token 统计 | 第3周 Day2 |
| `roles_demo.py` | system 人设对比实验（通用 vs 项目管理助手）| 第3周 Day3 |
| `chatbot.py` | 多轮对话机器人，上下文条数递增演示 | 第3周 Day4 |
| `structured_output.py` | temperature 对比 + JSON mode 三段递进 | 第3周 Day5 |
| `pm_assistant.py` | 综合：项目管理助手专版（/风险 /周报 /沟通 /风险json）| 第3周 周末 |
| `prompt_builder.py` | 提示词四要素构建器 | 第4周 Day1 |
| `prompt_compare.py` | Zero-shot / Few-shot / CoT 对比实验 | 第4周 Day2 |
| `prompts/` | 提示词版本库：risk_v1 / v2 + CHANGELOG | 第4周 Day3 |
| `prompt_library.py` | 版本加载 + A/B 对比（v1散文 vs v2可解析JSON）| 第4周 Day3 |
| `ten_scenarios.py` | 10 个场景提示词批量测试（配置驱动）| 第4周 Day4 |
| `weekly_report.py` | 成品：周报生成器（提示词+API+文件存档）| 第4周 Day5 |
| `weekly_report_output.md` | 周报生成器运行产物 | 第4周 Day5 |
| `embedding.py` | 轻量向量化：字符 n-gram + TF-IDF + 余弦相似度 | 第5周 Day3 |
| `chunker.py` | 文档分块：定长/重叠/按标题 | 第5周 Day2 |
| `mini_rag.py` | 手写 RAG 全链路（核心）：切分→向量化→检索→生成 | 第5周 Day4 |
| `vector_store.py` | 纯 Python 向量库：存向量+元数据过滤+持久化 | 第5周 Day5 |
| `chroma_rag.py` | chromadb 版本（可选，未装则优雅跳过）| 第5周 Day5 |
| `real_docs_test.py` | 真实文档测试：10 份文档 × 10 问 → 效果记录 | 第5周 周末 |
| `sample_docs/` | 10 份示例项目文档（首次运行自动生成）| 第5周 周末 |
| `rag_test_result.md` | 10 问效果记录（运行产物）| 第5周 周末 |
| `rag_core.py` | 公共 RAG 引擎：读文档→分块→建库（本周复用）| 第6周
| `recall_analysis.py` | 召回归因：10 条答砸 case 分四类 | 第6周 Day1 |
| `hybrid_search.py` | BM25 + 向量 + RRF 融合 + Rerank（手写）| 第6周 Day2 |
| `query_rewrite.py` | 指代消解/扩展/纠错/Lost in Middle/去重 | 第6周 Day3 |
| `citation.py` | 引用溯源四层 + 程序化校验 | 第6周 Day4 |
| `hallucination_guard.py` | 三道闸 + 阈值扫描（演示）| 第6周 Day5 |
| `guard_engine.py` | 幻觉治理纯函数（无副作用，供评测调用）| 第6周 Day5 |
| `rag_eval.py` | 50 条评测 → 指标 → 《RAG 评测报告 V1》| 第6周 周末 |
| `eval_set.json` / `eval_report.md` | 固定评测集 / 评测报告（运行产物）| 第6周 周末 |
| `rag_pkg/` | RAG 工程化包：loader/chunker/retriever/generator/pipeline 五层 | 第7周 Day1 |
| `office_loader.py` | Excel/Word 解析（在 rag_pkg 内，真依赖+降级兜底）| 第7周 Day2 |
| `day1_modular.py` | 分层重构演示：逐层拆解 + pipeline 一行问答 | 第7周 Day1 |
| `day2_excel_ingest.py` | 读 Excel 风险台账入库 + 提问（含生成示例 xlsx）| 第7周 Day2 |
| `day3_access_control.py` | 按 project 元数据做权限隔离 | 第7周 Day3 |
| `day4_cost_estimator.py` | Token 计费 + 缓存 + 成本表 | 第7周 Day4 |
| `rag_service.py` | 服务层：`ask()` 单一入口，无副作用+懒加载 | 第7周 Day5 |
| `risk_register.xlsx` | 示例风险台账（day2 首次运行生成）| 第7周 Day2 |
| `agent_llm.py` | Function Calling 适配器（Mock/真实双模式，不改 llm_client）| 第8周 Day2 |
| `agent_core.py` | Agent 引擎：`ToolRegistry` + `Agent.run()` ReAct 循环 + trace + max_steps | 第8周 Day4 |
| `agent_tools.py` | 三工具 + OpenAI Schema + 参数校验器（知识库工具接 `rag_service.ask`）| 第8周 Day3 |
| `day1_react_demo.py` | ReAct 循环图 + 10 场景适合/不适合判断 | 第8周 Day1 |
| `day2_function_call.py` | Function Calling 四步拆解 + messages 结构 | 第8周 Day2 |
| `day3_tool_schema.py` | 烂/好 Schema 对比 + 6 组参数校验用例 | 第8周 Day3 |
| `day4_agent_single.py` | 单工具 Agent 闭环（含能力外问题对照）| 第8周 Day4 |
| `day5_agent_multi.py` | 多轮串行两工具调用（对比单工具路径）| 第8周 Day5 |
| `weekend_agent_app.py` | 三工具 Agent 初版（演示 / `--interactive` / `--user`）| 第8周 周末 |
| `memory.py` | 短期窗口按轮次裁剪 + 长期 JSON 记忆（scope 隔离）| 第9周 Day1 |
| `agent_tools_ext.py` | 四工具扩展集（查/建/列/通知）+ Schema + 写工具标记 | 第9周 Day2 |
| `agent_llm_ext.py` | 扩展 Function Calling 适配器（真实透传 / Mock 支持并行与条件链）| 第9周 Day2 |
| `orchestrator.py` | ToolRouter 路由 + plan_batches 依赖分层 + 并行/串行执行 | 第9周 Day2 |
| `local_store.py` | 真读写本地文件：写前备份 + 原子写 + 审计 + 通知不外发 | 第9周 Day5 |
| `memory_agent.py` | 第9周成品引擎：记忆 + 路由 + 编排 + 写护栏 | 第9周 |
| `day1_memory.py` | 裁剪配对保护 + 长期记忆隔离 + 多轮对话 | 第9周 Day1 |
| `day2_orchestration.py` | 路由 token 对比 + 并行/串行 + 读写护栏对照 | 第9周 Day2 |
| `day3_workflow_vs_agent.py` | 同场景 Workflow 与 Agent 双路径实测 + 5 场景选型矩阵 | 第9周 Day3 |
| `day4_dify_blueprint.py` | 手写 ↔ Dify 配置对照表 + 8 步操作清单 | 第9周 Day4 |
| `dify_agent_blueprint.yaml` | Dify 对照配置清单（非可直接导入 DSL）| 第9周 Day4 |
| `day5_system_integration.py` | 真读写本地文件 + 备份/审计/不外发核验（`--allow-write`）| 第9周 Day5 |
| `weekend_scenarios.py` | 风险识别 + 待办提取两场景端到端 | 第9周 周末 |
| `data/` | 运行产物：todos.json / notifications.jsonl / audit.jsonl / 备份 | 第9周 Day5 |
| `requirements.txt` | 依赖清单 | 第1周 Day2（第5周+numpy，第7周+openpyxl/python-docx）|

`sample_weekly.md`、`risk_report.json`、`wordcount_result.txt`、`app.log` 是运行生成物，可删。

## 本地运行

```bash
# 建环境（首次）
py -3.14 -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt

# 运行示例
.venv/Scripts/python.exe day1_syntax.py
.venv/Scripts/python.exe todo.py

# 第3周：大模型 API（无需密钥，Mock 模式直接跑）
.venv/Scripts/python.exe llm_client.py       # 连通性自检
.venv/Scripts/python.exe day5_llm.py         # 单次调用
.venv/Scripts/python.exe roles_demo.py       # 人设对比
.venv/Scripts/python.exe structured_output.py # 结构化输出
.venv/Scripts/python.exe chatbot.py          # 多轮对话（输入“退出”结束）
.venv/Scripts/python.exe pm_assistant.py     # 项目管理助手（输入 /help 看指令）

# 第4周：提示词工程（无需密钥，Mock 模式直接跑）
.venv/Scripts/python.exe prompt_builder.py   # 四要素构建器
.venv/Scripts/python.exe prompt_compare.py   # 三种提示策略对比
.venv/Scripts/python.exe prompt_library.py   # 提示词版本 A/B
.venv/Scripts/python.exe ten_scenarios.py    # 10场景批量测试
.venv/Scripts/python.exe weekly_report.py    # 周报生成器（阶段1成品）

# 第5周：RAG（无需密钥，Mock 模式直接跑；需 numpy）
.venv/Scripts/python.exe embedding.py         # 向量化 + 余弦相似度
.venv/Scripts/python.exe chunker.py           # 三种分块策略对比
.venv/Scripts/python.exe mini_rag.py          # 手写 RAG 全链路（核心）
.venv/Scripts/python.exe vector_store.py      # 手写向量库 + 过滤检索
.venv/Scripts/python.exe chroma_rag.py        # chromadb 版（未装会跳过）
.venv/Scripts/python.exe real_docs_test.py    # 真实文档 10 问测试

# 第6周：RAG 调优（无需密钥，Mock 模式直接跑；无新增依赖）
.venv/Scripts/python.exe recall_analysis.py   # 召回归因分析
.venv/Scripts/python.exe hybrid_search.py     # 混合检索 + Rerank
.venv/Scripts/python.exe query_rewrite.py     # Query 改写 + 上下文拼接
.venv/Scripts/python.exe citation.py          # 引用溯源 + 校验
.venv/Scripts/python.exe hallucination_guard.py # 幻觉治理 + 阈值扫描
.venv/Scripts/python.exe rag_eval.py          # 50 条评测 → 报告

# 第7周：RAG 项目化（需 openpyxl + python-docx；无 key 也能跑）
.venv/Scripts/python.exe day1_modular.py      # 分层重构演示
.venv/Scripts/python.exe day2_excel_ingest.py # Excel 台账入库（首次生成 xlsx）
.venv/Scripts/python.exe day3_access_control.py # 权限隔离
.venv/Scripts/python.exe day4_cost_estimator.py # 成本估算 + 缓存
.venv/Scripts/python.exe rag_service.py       # 服务层自检（ask 单一入口）
# 各层单独自检
.venv/Scripts/python.exe -m rag_pkg.loader
.venv/Scripts/python.exe -m rag_pkg.pipeline

# 第8周：Agent 原理（无需密钥，Mock 模式直接跑；无新增依赖）
.venv/Scripts/python.exe day1_react_demo.py       # ReAct 循环 + 10 场景判断
.venv/Scripts/python.exe day2_function_call.py    # Function Calling 四步
.venv/Scripts/python.exe day3_tool_schema.py      # Schema 对比 + 参数校验
.venv/Scripts/python.exe day4_agent_single.py     # 单工具 Agent 闭环
.venv/Scripts/python.exe day5_agent_multi.py      # 多轮串行两工具
.venv/Scripts/python.exe weekend_agent_app.py     # 三工具 Agent 初版（演示模式）
.venv/Scripts/python.exe weekend_agent_app.py --interactive  # 交互模式
.venv/Scripts/python.exe weekend_agent_app.py --user guest   # 权限隔离验证

# 第9周：Agent 工程化（无需密钥，Mock 模式直接跑；无新增依赖）
.venv/Scripts/python.exe day1_memory.py            # 记忆裁剪 + 长期记忆隔离
.venv/Scripts/python.exe day2_orchestration.py     # 路由 + 并行/串行 + 写护栏
.venv/Scripts/python.exe day3_workflow_vs_agent.py # Workflow vs Agent 双路径
.venv/Scripts/python.exe day4_dify_blueprint.py    # Dify 对照配置清单
.venv/Scripts/python.exe day5_system_integration.py            # 默认只读
.venv/Scripts/python.exe day5_system_integration.py --allow-write  # 授权写并核验落盘
.venv/Scripts/python.exe weekend_scenarios.py      # 两场景端到端（产出 data/ 证据）
```

## 阶段状态

- **阶段 1 ✅ 收官（第 1~4 周）**：能独立调 API、能写提示词解决具体问题、有 `pm_assistant.py` 和 `weekly_report.py` 两个能跑的 AI 应用。复盘见 `FDE-第4周-周末-阶段1验收`。
- **阶段 2 ✅ 收官（第 5~7 周）**：第 5 周手写 RAG 全链路 + 向量库 + 真实文档测试；第 6 周 RAG 调优（召回分析 / 混合检索+Rerank / Query改写 / 引用溯源 / 幻觉治理 / 50条评测）；第 7 周 RAG 项目化（五层重构 `rag_pkg/` / Excel+Word 解析 / 元数据权限隔离 / 成本估算+缓存 / `rag_service.ask()` 服务层）。验收见 `FDE-第7周-周末-阶段2验收`。
- **阶段 3 进行中（第 8~10 周）**：第 8 周手写 Agent 原理（ReAct / Function Calling / 工具 Schema / 单工具与多轮调用 / 三工具初版），第 7 周 `rag_service.ask()` 作为 `search_knowledge_base` 工具接入并透传权限；第 9 周 Agent 工程化（短期按轮次裁剪 + 长期 scope 记忆 / 四工具路由与并行串行编排 / Workflow vs Agent 选型 / Dify 对照配置 / 真读写本地文件 + 写护栏 + 审计），周末两场景端到端跑通，验收见 `FDE-第9周-周末-场景落地`。下一步第 10 周 MCP + 框架与阶段 3 验收。

> 技术决策：DeepSeek 无 embedding API，用本地字符 n-gram + TF-IDF，`embed()` 接口和真模型一致，以后换 BGE/OpenAI embeddings 只改一个函数。chromadb 因 Python 3.14 兼容 + 网络问题未装，第5周 Day5 用纯 Python 手写向量库替代，原理相同、面试更值钱。第7周新增工程化决策：把散装 RAG 重构成 `rag_pkg/` 五层（依赖单向向下），服务层 `rag_service.ask()` 采用无副作用 + 懒加载单例，权限在检索层做（越权数据不进 Prompt），Excel/Word 解析依赖（openpyxl/python-docx）做 ImportError 降级兜底。第8周新增 Agent 决策：不改 `llm_client.py`，另建 `agent_llm.py` 适配 Function Calling（开闭原则，前七周零回归）；模型只输出 tool_calls 不执行代码，工具层做 Schema 校验并把异常转成 tool 消息回传；循环设 max_steps 防无限调用，trace 记录逐步轨迹供交付复盘。第9周新增工程化决策：另建 `agent_llm_ext.py` / `memory_agent.py` 而不改第8周代码（前八周零回归）；短期记忆按轮次裁剪以护住 assistant(tool_calls) 与 role=tool 配对，长期记忆按 scope 隔离后注入 system；工具先打分路由缩候选，再按依赖分批次并行/串行；写操作默认关闭，显式 `--allow-write` 才放行，写前备份 + 原子写 + 审计日志，通知只出草稿 `delivered=False` 绝不自动外发。

## 学习路线

完整 18 周计划见知识库中的 `FDE转行学习计划-18周每日安排`。
总纲见 `FDE转行落地方案`。

## 密钥安全

`.env` 存放 API Key，已被 `.gitignore` 排除，不会推送到 GitHub。复制 `.env.example` 为 `.env` 后填入自己的 key。
