"""
文档分块：定长切 / 重叠切 / 按标题切。
RAG 效果的第一道关——切得好不好，直接决定后面检索准不准。

Java 对照：相当于一个 String 分词器，滑动窗口是核心算法。
"""

import re

CHUNK_SIZE = 300
OVERLAP = 50


def split_by_size(text: str, size: int = CHUNK_SIZE, overlap: int = OVERLAP) -> list[str]:
    """定长切 + 重叠：用滑动窗口，窗口前进 size-overlap。"""
    if size <= 0:
        raise ValueError("size 必须 > 0")
    if overlap < 0 or overlap >= size:
        raise ValueError("overlap 必须 >= 0 且 < size")
    text = text.strip()
    if not text:
        return []

    chunks = []
    start = 0
    while start < len(text):
        end = start + size
        chunks.append(text[start:end])
        if end >= len(text):
            break
        start = end - overlap  # 关键：回退 overlap，制造重叠
    return chunks


def split_by_heading(text: str, max_size: int = 500) -> list[str]:
    """按 Markdown 标题切：一个章节一块，超长章节再定长切。"""
    lines = text.split("\n")
    sections: list[str] = []
    current: list[str] = []

    for line in lines:
        if re.match(r"^#{1,6}\s", line) and current:
            sections.append("\n".join(current).strip())
            current = [line]
        else:
            current.append(line)
    if current:
        sections.append("\n".join(current).strip())

    # 超长章节二次切分
    result: list[str] = []
    for sec in sections:
        if len(sec) > max_size:
            result.extend(split_by_size(sec, size=max_size, overlap=50))
        elif sec:
            result.append(sec)
    return result


if __name__ == "__main__":
    print("=" * 60)
    print("chunker.py 自检 —— 三种分块策略")
    print("=" * 60)

    demo = (
        "项目周报\n"
        "本周完成需求评审和接口设计。接口开发进度 80%，预计下周完成。\n"
        "风险：外部接口联调延迟 3 天，可能影响关键路径。客户尚未知情，需尽快同步。\n"
        "下周计划：完成接口开发，启动集成测试，同时准备给客户的进度说明。\n"
        "需要协调：请资源方确认联调窗口。"
    ) * 3  # 复制几遍，凑够长度好看切分效果

    print(f"\n原文长度：{len(demo)} 字\n")

    print("【1. 定长切 size=100, overlap=0】")
    fixed = split_by_size(demo, size=100, overlap=0)
    for i, c in enumerate(fixed[:4]):
        print(f"   块{i+1}({len(c)}字): {c[:40]}...")
    print(f"   共 {len(fixed)} 块")

    print("\n【2. 重叠切 size=100, overlap=20】")
    overlap_chunks = split_by_size(demo, size=100, overlap=20)
    for i in range(min(2, len(overlap_chunks) - 1)):
        tail = overlap_chunks[i][-20:]
        head = overlap_chunks[i + 1][:20]
        print(f"   块{i+1}尾部: ...{tail}")
        print(f"   块{i+2}头部: {head}...  ← 和上一块尾部相同（重叠区）")
    print(f"   共 {len(overlap_chunks)} 块")

    print("\n【3. 按标题切】")
    md = """# 项目背景
这是一个企业项目管理智能体项目。

# 风险清单
## 高风险
接口联调延迟3天。
## 中风险
客户预期存在落差。

# 下周计划
完成接口开发，启动集成测试。"""
    by_head = split_by_heading(md)
    for i, c in enumerate(by_head):
        print(f"   块{i+1}: {c[:35].replace(chr(10),' / ')}...")
    print(f"   共 {len(by_head)} 块")

    print("\n【调参提示】把 split_by_size 的 size 改成 100 或 800，")
    print("  对比块数和语义完整性，体会 Chunk 大小的取舍。")
