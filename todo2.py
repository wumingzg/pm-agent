import json

text = '{"name": "张三", "age": 30}'    # 注意是字符串
data = json.loads(text)
print(data["name"])                       # 张三
print(type(data))   