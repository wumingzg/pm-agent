# -*- coding: utf-8 -*-
"""
day3_http.py — Day1 HTTP 请求示例 + Day4 密钥读取
GET/POST、timeout、raise_for_status、.json()、Mock/真实双模式
运行：.venv/Scripts/python.exe day3_http.py
"""

import os
from dotenv import load_dotenv

# ========== 开关：True=Mock（不联网），False=真实请求 ==========
USE_MOCK = False
BASE_URL = "https://httpbin.org"

# Day4：从 .env 读密钥，不写死在代码里
load_dotenv()
API_KEY = os.getenv("DEEPSEEK_API_KEY")


def demo_get():
    """GET 请求：取数据"""
    print("\n【GET 请求】")
    if USE_MOCK:
        # Mock 模式：模拟一个 HTTP 响应，流程照样走通
        print("  (Mock 模式，不联网)")
        data = {
            "url": f"{BASE_URL}/get",
            "origin": "127.0.0.1",
            "headers": {"Host": "httpbin.org"},
        }
        print(f"  状态码：200")
        print(f"  url 字段：{data['url']}")
        print(f"  origin 字段：{data['origin']}")
    else:
        # 真实模式：真的发请求
        import requests
        try:
            resp = requests.get(f"{BASE_URL}/get", timeout=5)
            resp.raise_for_status()          # 非 2xx 抛异常
            data = resp.json()               # JSON → dict
            print(f"  状态码：{resp.status_code}")
            print(f"  url 字段：{data.get('url')}")
            print(f"  origin 字段：{data.get('origin')}")
        except Exception as e:
            print(f"  请求失败：{e}（这就是 timeout + raise_for_status 的价值）")


def demo_post():
    """POST 请求：提交数据"""
    print("\n【POST 请求】")
    payload = {"project": "PM Agent", "status": "延期", "risks": 3}
    if USE_MOCK:
        print("  (Mock 模式，不联网)")
        print(f"  发送的数据：{payload}")
        print("  状态码：200")
        print(f"  服务器回显：{payload}")
    else:
        import requests
        try:
            # json= 参数自动转 JSON 并设置 Content-Type
            resp = requests.post(f"{BASE_URL}/post", json=payload, timeout=5)
            resp.raise_for_status()
            echo = resp.json().get("json")
            print(f"  发送的数据：{payload}")
            print(f"  状态码：{resp.status_code}")
            print(f"  服务器回显：{echo}")
        except Exception as e:
            print(f"  请求失败：{e}")


def demo_auth():
    """Day4：演示密钥从 .env 读取，不写死"""
    print("\n【密钥读取（Day4）】")
    if API_KEY:
        print(f"  从 .env 读到密钥：{API_KEY[:6]}...（只显示前 6 位）")
        print("  用法：headers={'Authorization': f'Bearer {API_KEY}'}")
    else:
        print("  没找到密钥（.env 未填），走 Mock 模式——不影响学习")
        print("  以后申请了 key，填进 .env 即可无缝切换")


def main():
    print("=" * 50)
    print(f"HTTP 请求示例（{'Mock' if USE_MOCK else '真实'}模式）")
    print("=" * 50)
    demo_get()
    demo_post()
    demo_auth()
    print("\n" + "=" * 50)
    print("提示：把 USE_MOCK 改成 False 可试真实请求（需联网）")
    print("=" * 50)


if __name__ == "__main__":
    main()
