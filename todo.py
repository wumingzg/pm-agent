# -*- coding: utf-8 -*-
"""
todo.py — Day5 第一个小程序：命令行待办管理器
功能：查看 / 添加 / 标记完成 / 删除，数据存内存 list of dict
运行：.venv/Scripts/python.exe todo.py
"""

tasks = []          # 存所有任务，每个任务是一个 dict
next_id = 1         # 下一个任务的 id


def list_tasks():
    """查看所有任务"""
    if not tasks:
        print("（暂无任务，先添加一条吧）")
        return
    for t in tasks:
        status = "✓" if t["done"] else " "
        print(f"  {t['id']}. [{status}] {t['title']}")


def add_task():
    """添加任务"""
    global next_id                      # 改全局变量要声明 global
    title = input("输入任务内容：").strip()
    if not title:
        print("内容不能为空")
        return
    tasks.append({"id": next_id, "title": title, "done": False})
    print(f"已添加：{title}（id={next_id}）")
    next_id += 1


def toggle_task():
    """标记完成 / 取消完成"""
    tid = int(input("输入要切换的任务 id："))
    for t in tasks:
        if t["id"] == tid:
            t["done"] = not t["done"]   # 取反
            state = "已完成" if t["done"] else "未完成"
            print(f"已更新：{t['title']} → {state}")
            return
    print("没找到这个 id")


def delete_task():
    """删除任务"""
    tid = int(input("输入要删除的任务 id："))
    for i, t in enumerate(tasks):
        if t["id"] == tid:
            removed = tasks.pop(i)      # 按下标删除
            print(f"已删除：{removed['title']}")
            return
    print("没找到这个 id")


def main():
    """主循环"""
    while True:
        print("\n===== 待办管理器 =====")
        print("1. 查看任务   2. 添加任务")
        print("3. 标记完成   4. 删除任务")
        print("0. 退出")
        choice = input("请选择：").strip()
        if choice == "1":
            list_tasks()
        elif choice == "2":
            add_task()
        elif choice == "3":
            toggle_task()
        elif choice == "4":
            delete_task()
        elif choice == "0":
            print("再见！")
            break
        else:
            print("无效选择，请重新输入")


if __name__ == "__main__":
    main()
