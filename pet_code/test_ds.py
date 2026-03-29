"""
test.py - 最小智能循环：调用 DeepSeek API 并执行一个函数
"""

import requests
import json
from datetime import datetime
from dotenv import load_dotenv
import os
import sys

# 加载 .env 文件中的环境变量
load_dotenv()

# 获取 API 密钥
api_key = os.getenv("DEEPSEEK_API_KEY")
if not api_key:
    print("错误：请在 .env 文件中设置 DEEPSEEK_API_KEY")
    sys.exit(1)

#DeepSeek API 端点
base_url="https://api.deepseek.com/v1/chat/completions"

def get_current_time(timezone: str = None) -> str:
    """获取当前时间（示例函数）"""
    # 这里简化处理，忽略时区参数
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

# 定义工具（函数）列表，供 DeepSeek 模型调用
tools = [
    {
        "type": "function",
        "function": {
            "name": "get_current_time",
            "description": "获取当前日期和时间",
            "parameters": {
                "type": "object",
                "properties": {
                    "timezone": {
                        "type": "string",
                        "description": "时区，如 Asia/Shanghai,可省略"
                    }
                },
                "required": []
            }
        }
    }
]

def call_deepseek(messages, tools=None):
    """发送请求到 DeepSeek API,返回响应 JSON"""
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": "deepseek-chat",
        "messages": messages,
        "temperature": 0.7,
    }
    if tools:
        payload["tools"] = tools
        payload["tool_choice"] = "auto"  # 让模型自动决定是否调用工具

    response = requests.post(base_url, headers=headers, json=payload)
    if response.status_code != 200:
        raise Exception(f"API 请求失败: {response.text}")
    return response.json()

def agent_loop(user_input):
    """智能体主循环：接收用户输入，返回最终回答"""
    # 初始化对话历史
    messages = [{"role": "user", "content": user_input}]
    
    # 第一轮：向模型发送用户消息和工具列表
    response_json = call_deepseek(messages, tools)
    assistant_message = response_json["choices"][0]["message"]
    messages.append(assistant_message)  # 保存助手的回复
    
    # 检查是否需要调用工具
    if assistant_message.get("tool_calls"):
        # 遍历所有工具调用（这里只有一个工具，但循环处理更通用）
        for tool_call in assistant_message["tool_calls"]:
            func_name = tool_call["function"]["name"]
            func_args = json.loads(tool_call["function"]["arguments"])
            
            # 执行本地函数
            if func_name == "get_current_time":
                result = get_current_time(**func_args)
            else:
                result = f"未知函数: {func_name}"
            
            # 将工具执行结果作为消息返回给模型
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call["id"],
                "content": result
            })
        
        # 第二轮：将工具结果发送给模型，获取最终回答
        response_json = call_deepseek(messages)  # 不再传入 tools，因为工具已经执行完毕
        final_message = response_json["choices"][0]["message"]["content"]
        messages.append({"role": "assistant", "content": final_message})
        return final_message
    else:
        # 没有工具调用，直接返回回复内容
        return assistant_message["content"]

# ==================== 测试 ====================
if __name__ == "__main__":
    print("测试：现在几点了？")
    reply = agent_loop("现在几点了？")
    print("助手回复:",reply)
    
    print("\n测试:你好,介绍一下自己")
    reply = agent_loop("你好,介绍一下自己")
    print("助手回复:",reply)