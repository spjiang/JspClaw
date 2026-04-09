"""
DeepSeek Function Call 完整演示

调用流程：
  1. 客户端 → 发送用户消息 + tools 定义 → DeepSeek
  2. DeepSeek → 返回 tool_calls（告诉我们要调用哪个函数、传什么参数）
  3. 客户端 → 执行本地函数，得到结果
  4. 客户端 → 将函数结果 append 到消息历史 → 再次请求 DeepSeek
  5. DeepSeek → 根据函数结果生成最终自然语言回复

运行前置条件：
  1. 复制 backend/.env.example 为 backend/.env，填入 DEEPSEEK_API_KEY
  2. pip install openai pydantic-settings
  3. cd backend && python demos/function_call_demo.py
"""

from __future__ import annotations

import json

from openai import OpenAI

from app.core.config import settings

# ─────────────────────────────────────────────
# 1. 初始化 DeepSeek 客户端（兼容 OpenAI SDK）
# ─────────────────────────────────────────────
client = OpenAI(
    api_key=settings.DEEPSEEK_API_KEY,
    base_url=settings.DEEPSEEK_BASE_URL,
)

MODEL = settings.DEEPSEEK_MODEL


# ─────────────────────────────────────────────
# 2. 定义本地工具函数（模拟真实业务逻辑）
# ─────────────────────────────────────────────
def get_weather(city: str, unit: str = "celsius") -> dict:
    """模拟查询天气（真实场景可调用天气 API）。"""
    mock_data = {
        "北京": {"temp": 12, "condition": "晴天", "humidity": 30},
        "上海": {"temp": 18, "condition": "多云", "humidity": 65},
        "广州": {"temp": 25, "condition": "小雨", "humidity": 80},
    }
    weather = mock_data.get(city, {"temp": 20, "condition": "未知", "humidity": 50})
    temp = weather["temp"]
    if unit == "fahrenheit":
        temp = temp * 9 / 5 + 32
    return {
        "city": city,
        "temperature": temp,
        "unit": unit,
        "condition": weather["condition"],
        "humidity": weather["humidity"],
    }


def calculate(expression: str) -> dict:
    """安全地计算数学表达式（仅允许数字和基本运算符）。"""
    allowed = set("0123456789+-*/()., ")
    if not all(c in allowed for c in expression):
        return {"error": "表达式包含非法字符"}
    try:
        result = eval(expression)  # noqa: S307  # demo 中简化处理，生产请用 ast.literal_eval
        return {"expression": expression, "result": result}
    except Exception as e:
        return {"error": str(e)}


# ─────────────────────────────────────────────
# 3. 向 DeepSeek 声明工具（JSON Schema 格式）
# ─────────────────────────────────────────────
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "查询指定城市的实时天气信息，包括温度、天气状况和湿度。",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "城市名称，例如：北京、上海、广州",
                    },
                    "unit": {
                        "type": "string",
                        "enum": ["celsius", "fahrenheit"],
                        "description": "温度单位，默认 celsius（摄氏度）",
                    },
                },
                "required": ["city"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculate",
            "description": "计算数学表达式，支持加减乘除和括号。",
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {
                        "type": "string",
                        "description": "要计算的数学表达式，例如：(3 + 5) * 2",
                    }
                },
                "required": ["expression"],
            },
        },
    },
]

# 本地函数注册表，用于根据函数名动态调用
FUNCTION_REGISTRY = {
    "get_weather": get_weather,
    "calculate": calculate,
}


# ─────────────────────────────────────────────
# 4. 执行 DeepSeek 返回的 tool_calls
# ─────────────────────────────────────────────
def execute_tool_calls(tool_calls: list) -> list[dict]:
    """执行所有 tool_calls，返回每个工具的结果消息。"""
    results = []
    for call in tool_calls:
        func_name = call.function.name
        func_args = json.loads(call.function.arguments)

        print(f"\n  ▶ 执行工具: {func_name}")
        print(f"    参数: {json.dumps(func_args, ensure_ascii=False)}")

        func = FUNCTION_REGISTRY.get(func_name)
        if func is None:
            result = {"error": f"未找到工具: {func_name}"}
        else:
            result = func(**func_args)

        print(f"    结果: {json.dumps(result, ensure_ascii=False)}")

        results.append({
            "role": "tool",
            "tool_call_id": call.id,
            "content": json.dumps(result, ensure_ascii=False),
        })
    return results


# ─────────────────────────────────────────────
# 5. 完整的 Function Call 对话流程
# ─────────────────────────────────────────────
def chat_with_function_call(user_message: str) -> str:
    """
    完整 Function Call 流程：
      Round 1: 用户消息 + tools → 模型返回 tool_calls
      Round 2: 工具执行结果 → 模型生成最终回复
    """
    print(f"\n{'='*60}")
    print(f"用户: {user_message}")
    print("="*60)

    messages = [
        {"role": "system", "content": "你是一个智能助手，可以查询天气和进行数学计算。"},
        {"role": "user", "content": user_message},
    ]

    # ── Round 1: 发送消息，模型决定是否调用工具 ──
    print("\n[Round 1] 发送请求到 DeepSeek...")
    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        tools=TOOLS,
        tool_choice="auto",  # auto / none / required
    )

    assistant_message = response.choices[0].message
    finish_reason = response.choices[0].finish_reason

    print(f"  finish_reason: {finish_reason}")

    # 如果模型不需要调用工具，直接返回
    if finish_reason != "tool_calls":
        print(f"\n模型直接回复（无需工具）：\n{assistant_message.content}")
        return assistant_message.content

    # ── Round 2: 执行工具，将结果送回模型 ──
    print(f"\n[Round 2] 模型请求调用 {len(assistant_message.tool_calls)} 个工具...")

    # 将 assistant 的 tool_calls 消息加入历史
    messages.append(assistant_message)

    # 执行工具并收集结果
    tool_results = execute_tool_calls(assistant_message.tool_calls)
    messages.extend(tool_results)

    # 再次请求模型，让它根据工具结果生成最终回复
    print("\n[Round 3] 将工具结果送回 DeepSeek 生成最终回复...")
    final_response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        tools=TOOLS,
    )

    final_answer = final_response.choices[0].message.content
    print(f"\n最终回复:\n{final_answer}")
    return final_answer


# ─────────────────────────────────────────────
# 6. 运行演示
# ─────────────────────────────────────────────
def main() -> None:
    """运行三个测试用例，覆盖不同场景。"""

    # 场景一：单工具调用
    chat_with_function_call("北京今天天气怎么样？")

    # 场景二：数学计算
    chat_with_function_call("帮我算一下 (128 + 256) * 3 / 4 等于多少？")

    # 场景三：多工具调用（模型可能并行调用多个工具）
    chat_with_function_call("北京和上海今天的天气分别怎么样？哪个城市更适合户外运动？")


if __name__ == "__main__":
    main()
