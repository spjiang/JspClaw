# Function Call 调用流程详解

## 什么是 Function Call？

Function Call（工具调用）是大模型的一种能力：模型本身不执行函数，而是**识别用户意图 → 告诉客户端应该调用哪个函数、传哪些参数 → 客户端执行后把结果返给模型 → 模型生成自然语言回复**。

---

## 完整时序图

```
用户                  客户端（你的代码）              DeepSeek 模型
 │                         │                              │
 │── 输入问题 ─────────────▶│                              │
 │                         │── [消息 + tools 定义] ───────▶│
 │                         │                              │ 分析意图
 │                         │◀── tool_calls（函数名+参数）──│
 │                         │                              │
 │                         │ 执行本地函数（如查天气）        │
 │                         │── [工具结果] ────────────────▶│
 │                         │                              │ 组织语言
 │                         │◀── 最终自然语言回复 ───────────│
 │◀── 输出答案 ─────────────│                              │
```

---

## 分步拆解

### Step 1：客户端发送请求（携带 tools 定义）

```python
response = client.chat.completions.create(
    model="deepseek-chat",
    messages=[
        {"role": "user", "content": "北京今天天气怎么样？"}
    ],
    tools=[
        {
            "type": "function",
            "function": {
                "name": "get_weather",
                "description": "查询城市天气",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "city": {"type": "string"}
                    },
                    "required": ["city"]
                }
            }
        }
    ],
    tool_choice="auto"   # auto = 模型自行决定是否调用工具
)
```

`tools` 本质是一段 JSON Schema，告诉模型"你有哪些工具可以用、每个工具接收什么参数"。

---

### Step 2：模型返回 tool_calls

当模型判断需要调用工具时，`finish_reason` 会是 `"tool_calls"`，响应中包含：

```json
{
  "choices": [{
    "finish_reason": "tool_calls",
    "message": {
      "role": "assistant",
      "tool_calls": [
        {
          "id": "call_abc123",
          "type": "function",
          "function": {
            "name": "get_weather",
            "arguments": "{\"city\": \"北京\"}"
          }
        }
      ]
    }
  }]
}
```

> **注意**：模型只是"声明"要调用什么，**不会真的执行函数**，执行是客户端的责任。

---

### Step 3：客户端执行函数

```python
tool_call = response.choices[0].message.tool_calls[0]
func_name = tool_call.function.name          # "get_weather"
func_args = json.loads(tool_call.function.arguments)  # {"city": "北京"}

result = get_weather(**func_args)            # 本地函数执行
```

---

### Step 4：将结果送回模型

需要将整个对话历史 + 工具结果一起发送：

```python
messages = [
    {"role": "user", "content": "北京今天天气怎么样？"},
    assistant_message,          # 包含 tool_calls 的 assistant 消息（必须保留）
    {
        "role": "tool",
        "tool_call_id": "call_abc123",   # 必须与 tool_calls 中的 id 对应
        "content": json.dumps(result)    # 工具执行结果
    }
]

final = client.chat.completions.create(model="deepseek-chat", messages=messages)
```

---

### Step 5：模型生成最终回复

模型看到工具返回的数据后，用自然语言组织成用户友好的回答：

```
北京今天晴天，气温 12°C，湿度 30%，非常适合户外活动！
```

---

## tool_choice 参数说明

| 值 | 含义 |
|---|---|
| `"auto"` | 模型自行决定是否调用工具（推荐） |
| `"none"` | 强制不调用任何工具 |
| `"required"` | 强制必须调用至少一个工具 |
| `{"type": "function", "function": {"name": "xxx"}}` | 强制调用指定工具 |

---

## 并行工具调用（Parallel Tool Calls）

模型可以在一次响应中返回多个 `tool_calls`，例如同时查询北京和上海的天气。
客户端应遍历所有 `tool_calls` 分别执行，再将所有结果一次性返回给模型。

---

## Demo 文件位置

```
backend/demos/function_call_demo.py
```

### 运行方式

```bash
# 安装依赖
pip install openai

# 设置 API Key
export DEEPSEEK_API_KEY="your_api_key_here"

# 运行 demo
cd backend
python demos/function_call_demo.py
```
