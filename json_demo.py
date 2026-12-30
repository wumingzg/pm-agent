# -*- coding: utf-8 -*-
"""
json_demo.py — Day2 JSON 处理示例
loads/dumps、ensure_ascii=False、嵌套取值、从周报提取风险项
运行：.venv/Scripts/python.exe json_demo.py
"""

import json

# ========== 1. loads：JSON 字符串 → dict ==========
print("\n【1. json.loads：字符串 → dict】")
text = '{"name": "张三", "age": 30, "done": true}'
data = json.loads(text)
print(f"  原始字符串：{text}")
print(f"  转成 dict：{data}")
print(f"  类型：{type(data).__name__}")
print(f"  注意 true → {data['done']}（Python 是 True）")

# ========== 2. dumps：dict → JSON 字符串 ==========
print("\n【2. json.dumps：dict → 字符串】")
person = {"name": "张三", "age": 30}
print(f"  不加 ensure_ascii：{json.dumps(person)}")
print(f"  加 ensure_ascii=False：{json.dumps(person, ensure_ascii=False)}")
print("  ↑ 处理中文必须加，否则中文变 \\uXXXX 转义")

# ========== 3. 嵌套取值 ==========
print("\n【3. 嵌套结构取值】")
report = {
    "project": "PM Agent",
    "week": "2026-W50",
    "risks": [
        {"desc": "接口延期", "level": "高", "owner": "开发组"},
        {"desc": "人员不足", "level": "中", "owner": "产品组"},
        {"desc": "环境未就绪", "level": "高", "owner": "运维组"},
    ],
    "owner": {"name": "李四", "team": "平台组"},
}
print(f"  第一个风险：{report['risks'][0]['desc']}")
print(f"  负责人：{report['owner']['name']}")
print(f"  不存在的字段用 get：{report.get('budget', '未填')}")

# ========== 4. 格式化输出（调试神器） ==========
print("\n【4. 格式化输出 indent=2】")
print(json.dumps(report, ensure_ascii=False, indent=2))

# ========== 5. 实战：提取高风险项 ==========
print("\n【5. 实战：提取高风险项】")
high_risks = [r for r in report["risks"] if r["level"] == "高"]
print(f"  高风险共 {len(high_risks)} 项：")
for r in high_risks:
    print(f"    - {r['desc']}（负责人：{r.get('owner', '无')}）")

# 把结果转成 JSON 字符串保存（演示 dumps 的用途）
result_json = json.dumps(high_risks, ensure_ascii=False, indent=2)
print(f"\n  结果转成 JSON 字符串（前 80 字符）：\n  {result_json[:80]}...")

print("\n" + "=" * 50)
print("全部跑通！")
print("=" * 50)
