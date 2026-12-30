# 技术方案
架构：文档解析 -> 分块(300字/重叠50) -> Embedding -> 向量库 -> 检索Top3 -> 重排 -> LLM 生成。
Embedding 选型：原型用字符 n-gram + TF-IDF，生产换 BGE 中文模型。
向量库：原型纯 Python，生产用 chromadb 或 Milvus。