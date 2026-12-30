# -*- coding: utf-8 -*-
"""
day1_syntax.py — Java 视角学 Python · Day3-4 语法示例
每段都标注对应的 Java 写法，直接运行看输出。
运行：.venv/Scripts/python.exe day1_syntax.py
"""

print("=" * 50)
print("Python 语法示例（对照 Java）")
print("=" * 50)

# ========== 1. 变量与类型 ==========
# Java: int age = 30;  String name = "张三";  boolean ok = true;
print("\n【1. 变量与类型】")
age = 30
name = "张三"
ok = True                      # Python 是 True/False（大写），不是 true
print(f"age={age}, name={name}, ok={ok}")
print(f"类型：{type(age).__name__}, {type(name).__name__}, {type(ok).__name__}")

# ========== 2. 字符串 f-string ==========
# Java: "你好，" + name + "，你" + age + "岁" 或 String.format(...)
print("\n【2. 字符串 f-string】")
print(f"你好，{name}，你{age}岁")
print(f"明年你就 {age + 1} 岁了")   # {} 里可以写表达式

# ========== 3. List ≈ ArrayList ==========
# Java: List<String> tasks = new ArrayList<>(); tasks.add("写周报");
print("\n【3. List（≈ArrayList）】")
tasks = ["写周报", "开会", "review"]
tasks.append("修 Bug")            # add
print(f"全部：{tasks}")
print(f"第一个：{tasks[0]}")       # get(0)
print(f"最后一个：{tasks[-1]}")    # Java 没有的负索引
print(f"长度：{len(tasks)}")       # size()

# ========== 4. Dict ≈ HashMap ==========
# Java: Map<String,Integer> scores = new HashMap<>(); scores.put("张三", 90);
print("\n【4. Dict（≈HashMap）】")
scores = {"张三": 90, "李四": 85}
scores["王五"] = 92               # put
print(f"张三的分数：{scores['张三']}")
print(f"赵六的分数：{scores.get('赵六', 0)}")   # getOrDefault
for who, score in scores.items():               # entrySet() 遍历
    print(f"  {who} -> {score}")

# ========== 5. 切片（Java 没有） ==========
print("\n【5. 切片】")
nums = [0, 1, 2, 3, 4, 5]
print(f"nums[1:4] = {nums[1:4]}")    # 左闭右开
print(f"nums[:3]  = {nums[:3]}")     # 从头
print(f"nums[3:]  = {nums[3:]}")     # 到尾
print(f"nums[::-1]= {nums[::-1]}")   # 反转

# ========== 6. 循环与条件（缩进代替大括号） ==========
# Java: for (String t : tasks) { if (t.contains("周报")) { ... } }
print("\n【6. 循环与条件】")
for t in tasks:
    if "周报" in t:
        print(f"  找到周报类任务：{t}")
    else:
        print(f"  其他任务：{t}")

# while 循环：Java 没有 i++，用 i += 1
i = 0
while i < 3:
    print(f"  while i={i}")
    i += 1

# ========== 7. 函数（默认参数 + 多返回值） ==========
# Java: 方法要定义返回类型，返回多个值要封装对象
print("\n【7. 函数】")
def greet(person, prefix="你好"):   # 默认参数，Java 要写重载
    return f"{prefix}，{person}"

print(f"  {greet('张三')}")
print(f"  {greet('李四', '早上好')}")

def min_max(numbers):
    return min(numbers), max(numbers)   # 多返回值（tuple）

low, high = min_max([3, 1, 9, 2])       # 一行解包
print(f"  最小值={low}, 最大值={high}")

# ========== 8. 异常（try/except） ==========
# Java: try { ... } catch (Exception e) { ... }
print("\n【8. 异常】")
try:
    x = int("abc")              # 会抛 ValueError
except ValueError as e:
    print(f"  转换失败：{e}")
finally:
    print("  finally 一定执行")

# ========== 9. 类与 self（self ≈ this） ==========
# Java: class Task { String title; Task(String t){this.title=t;} void show(){...} }
print("\n【9. 类与 self】")
class Task:
    def __init__(self, title):          # 构造函数
        self.title = title              # self 就是 this
        self.done = False

    def show(self):                     # 方法第一个参数必须是 self
        status = "✓" if self.done else " "
        print(f"  [{status}] {self.title}")

task = Task("写周报")                   # Java 要 new，Python 不用
task.show()
task.done = True
task.show()

# ========== 附加：enumerate 带序号遍历 ==========
print("\n【附加：enumerate】")
for index, item in enumerate(tasks):
    print(f"  {index + 1}. {item}")

print("\n" + "=" * 50)
print("全部跑通！")
print("=" * 50)
