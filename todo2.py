class Task:
    def __init__(self, title):       # 构造函数，固定名字 __init__
        self.title = title           # self 就是 this，成员变量必须加 self.
        self.done = False

    def show(self):                  # 方法第一个参数必须是 self
        status = "✓" if self.done else " "
        print(f"[{status}] {self.title}")

t = Task("写周报")                   # 不用 new
t.show()