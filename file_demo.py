# -*- coding: utf-8 -*-
"""
file_demo.py — Day3 文件读写示例
with 语句、读 txt/md/csv、写文件、utf-8 编码、词频统计
运行：.venv/Scripts/python.exe file_demo.py
"""

from pathlib import Path

BASE = Path(__file__).parent
SAMPLE = BASE / "sample_weekly.md"


# ========== 1. 生成示例周报（如果不存在） ==========
def create_sample():
    if not SAMPLE.exists():
        content = """# 项目周报 2026-W50

## 本周进展
- PM Agent 知识库模块完成
- 接口联调进行中

## 风险与问题
- 【高风险】接口延期 2 天，依赖第三方团队
- 测试环境阻塞，数据库权限未开通
- 人员不足，风险：可能延期
- 需求变更，存在阻塞风险

## 下周计划
- 完成 RAG 检索调优
- 解决环境阻塞问题
"""
        SAMPLE.write_text(content, encoding="utf-8")
        print(f"  已生成示例周报：{SAMPLE.name}")
    else:
        print(f"  示例周报已存在：{SAMPLE.name}")


# ========== 2. 读文件（with 语句） ==========
print("\n【1. 读文件 with open】")
create_sample()
with open(SAMPLE, "r", encoding="utf-8") as f:
    content = f.read()
print(f"  读到 {len(content)} 个字符，前 40 字：{content[:40]}...")

# ========== 3. 逐行读 ==========
print("\n【2. 逐行读】")
with open(SAMPLE, "r", encoding="utf-8") as f:
    lines = [line.strip() for line in f if line.strip()]
print(f"  非空行共 {len(lines)} 行，前 3 行：")
for line in lines[:3]:
    print(f"    {line}")

# ========== 4. 词频统计 ==========
print("\n【3. 词频统计】")
keywords = ["延期", "风险", "阻塞", "卡点"]
for kw in keywords:
    count = content.count(kw)
    print(f"  {kw}：{count} 次")

# ========== 5. 写文件 ==========
print("\n【4. 写文件】")
output = BASE / "wordcount_result.txt"
with open(output, "w", encoding="utf-8") as f:
    f.write("周报风险词频统计\n")
    f.write("=" * 30 + "\n")
    for kw in keywords:
        f.write(f"{kw}：{content.count(kw)} 次\n")
print(f"  结果已写入：{output.name}")

# ========== 6. Path 路径操作 ==========
print("\n【5. pathlib 路径操作】")
print(f"  项目目录：{BASE}")
print(f"  周报文件存在：{SAMPLE.exists()}")
print(f"  拼路径示例：{BASE / '子目录' / '文件.txt'}")

print("\n" + "=" * 50)
print("全部跑通！")
print("=" * 50)
