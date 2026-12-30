# -*- coding: utf-8 -*-
"""
weekly_report_stats.py — 第2周周末综合项目
项目周报风险词频统计工具：读文件 + 词频统计 + JSON + 日志 + 异常处理
运行：.venv/Scripts/python.exe weekly_report_stats.py
"""

import json
import logging
from pathlib import Path

BASE = Path(__file__).parent

# 关键词可按需要增删——这就是工具的"可配置性"
KEYWORDS = ["延期", "风险", "阻塞", "卡点", "依赖", "资源不足"]

REPORT_FILE = BASE / "sample_weekly.md"     # 输入：周报
OUTPUT_JSON = BASE / "risk_report.json"     # 输出：统计报告
LOG_FILE = BASE / "app.log"                 # 日志


def setup_logging():
    """配置日志：同时写文件和打印到屏幕"""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[
            logging.FileHandler(LOG_FILE, encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )


def create_sample_if_missing():
    """没有周报就生成一份示例（带异常处理）"""
    if REPORT_FILE.exists():
        logging.info(f"使用已有周报：{REPORT_FILE.name}")
        return
    sample = """# 项目周报 2026-W50

## 本周进展
- PM Agent 知识库模块完成
- 接口联调进行中

## 风险与问题
- 【高风险】接口延期 2 天，依赖第三方团队
- 测试环境阻塞，数据库权限未开通
- 人员不足，存在延期风险
- 需求变更，出现阻塞和卡点
- 资源不足，需要增补人力

## 下周计划
- 完成 RAG 检索调优
- 解决环境阻塞问题
"""
    try:
        REPORT_FILE.write_text(sample, encoding="utf-8")
        logging.info(f"已生成示例周报：{REPORT_FILE.name}")
    except Exception as e:
        logging.exception(f"生成示例周报失败：{e}")
        raise


def read_report(path):
    """读周报文件，带异常兜底"""
    try:
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
        logging.info(f"读取周报成功，共 {len(content)} 字符")
        return content
    except FileNotFoundError:
        logging.error(f"周报文件不存在：{path}")
        return None
    except UnicodeDecodeError:
        logging.error(f"文件编码不是 utf-8：{path}")
        return None
    except Exception as e:
        logging.exception(f"读取文件时出错：{e}")
        return None


def count_keywords(text):
    """统计关键词词频"""
    stats = {}
    for kw in KEYWORDS:
        stats[kw] = text.count(kw)
    logging.info(f"词频统计完成：{stats}")
    return stats


def save_report(stats):
    """结果存成 JSON 文件"""
    result = {
        "source": REPORT_FILE.name,
        "keywords": KEYWORDS,
        "counts": stats,
        "total_signals": sum(stats.values()),
    }
    try:
        with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        logging.info(f"报告已保存：{OUTPUT_JSON.name}")
        return result
    except Exception as e:
        logging.exception(f"保存报告失败：{e}")
        return None


def print_result(result):
    """终端打印统计结果"""
    if not result:
        print("没有可显示的结果")
        return
    print("\n" + "=" * 50)
    print("周报风险词频统计报告")
    print("=" * 50)
    print(f"来源文件：{result['source']}")
    print("-" * 50)
    for kw, count in result["counts"].items():
        bar = "█" * count          # 用方块画简易柱状图
        print(f"  {kw:<8} {count:>2} 次  {bar}")
    print("-" * 50)
    print(f"风险信号总数：{result['total_signals']}")
    print("=" * 50)


def main():
    setup_logging()
    logging.info("=== 周报关键词统计工具启动 ===")

    create_sample_if_missing()
    content = read_report(REPORT_FILE)
    if content is None:
        logging.error("无法读取周报，程序优雅退出（不崩溃）")
        print("读取周报失败，请检查文件。详情见 app.log")
        return

    stats = count_keywords(content)
    result = save_report(stats)
    print_result(result)
    logging.info("=== 工具运行结束 ===")


if __name__ == "__main__":
    main()
