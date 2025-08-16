# Copyright 2020 Tsinghua SPMI Lab / Tasi, Author: Jingpeng Qin (qinjp91@gmail.com)
# This script realizes a Tool Agent for MCP calls and tool results processing, which will be writen to memory

import sys
from pathlib import Path
from Qwen_Agent.qwen_agent.agents import Assistant
import os
from dotenv import load_dotenv
from typing import Optional, List, Dict, Tuple
from datetime import datetime
import re


class ToolAgent:
    def __init__(self, mempath):
        load_dotenv(dotenv_path="/home/JingpengQin/deep-interact/code/DI_Agents/.env")

        self.model_name = os.getenv("MODEL_NAME")
        self.model_api_key = os.getenv("API_KEY")
        self.bot = self.init_agent_service()
        self.conversation_history = []
        self.user_query_history = []
        self.mcp_calls = []
        self.memory_path = mempath
        with open(self.memory_path, "w") as f:
            pass

    def init_agent_service(self):
        llm_cfg = {
            "model": self.model_name,
            "model_server": "https://dashscope.aliyuncs.com/compatible-mode/v1",
            # "model_server": "https://api.deepseek.com/v1",
            "api_key": self.model_api_key,
        }
        system = """
            你是负责进行工具调用的助手，你需要遵循给出的工具调用请求进行相应工具的调用，并返回整理后的工具调用的信息。
            你可以调用的工具包括：
            my-12306-mcp：用于查询火车车次信息
            my-flight-mcp：用于查询航班班次信息
            my-map-mcp：用于区域内景点和餐厅信息的查询，以及对地点序列进行规划
        """
        tools = [
            {
                "mcpServers": {
                    "my-12306-mcp": {
                        "command": "/home/DanSu/anaconda3/envs/dol/bin/python",
                        "args": ["/home/DanSu/Travel/12306-mcp/my_12306_mcp.py"],
                    },
                    "my-flight-mcp": {
                        "command": "/home/DanSu/anaconda3/envs/dol/bin/python",
                        "args": ["/home/DanSu/Travel/flight-mcp/my_flight_mcp.py"],
                    },
                    "my-map-mcp": {
                        "command": "/home/DanSu/anaconda3/envs/dol/bin/python",
                        "args": ["/home/DanSu/Travel/map-mcp/my_map_mcp.py"],
                    },
                }
            }
        ]
        bot = Assistant(
            llm=llm_cfg,
            name="ToolAgent",
            description="进行工具调用，并将结果写入memory",
            system_message=system,
            function_list=tools,
        )

        return bot

    def get_user_question(self, TaskInstruction: Optional[str] = None) -> None:
        base_prompt = f"""
        你需要处理的工具调用请求如下：
        {TaskInstruction}
        请调用对应接口，然后返回整理后的结果
        """
        self.conversation_history.append({"role": "user", "content": base_prompt})

    def get_response(self) -> Tuple[Dict[str, str], str]:
        messages = self.conversation_history
        for response in self.bot.run(messages):
            # print(f"Bot response: {response}")
            continue
        data = response

        with open(
            "/home/JingpengQin/deep-interact/code/DI_Agents/full_ToolAgent_log.txt",
            "a",
            encoding="utf-8",
        ) as f:
            f.write(f"Bot response: {data}\n\n")
            f.write("-" * 200 + "\n\n")

        used_list = []
        # 3. 一次遍历，配对 function_call 与 function 返回
        for i, item in enumerate(data):
            if item.get("function_call"):
                call = item["function_call"]
                # 找下一条 role == 'function' 的返回
                for j in range(i + 1, len(data)):
                    if data[j]["role"] == "function" and j not in used_list:
                        used_list.append(j)
                        ret = data[j]
                        self.mcp_calls.append(
                            {
                                "call_no": len(self.mcp_calls) + 1,
                                "tool": call["name"],
                                "arguments": call["arguments"],
                                "return": ret["content"],
                                "timestamp": datetime.now().isoformat(
                                    timespec="seconds"
                                ),
                            }
                        )
                        break  # 只取紧随的那一条

        if response and isinstance(response, list):
            # 如果 response 是 list，取最后一个
            response = response[-1]
        if isinstance(response, dict):
            self.conversation_history.append(response)
        return data, str(self.mcp_calls)

    def run(self, TaskInstruction: str) -> Tuple[str, str]:
        self.get_user_question(TaskInstruction)
        response, mcp_calls = self.get_response()
        with open(self.memory_path, "a") as f:
            f.write(f"TaskInstruction : \n {TaskInstruction}")
            f.write("\n" * 2)
            # f.write(f"""response : \n {response["content"]}""")
            f.write(f"MCP_calls:{str(mcp_calls)}")
        return response, mcp_calls

    def strip_think(self, content: str) -> str:
        clean_str = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL)
        return clean_str.strip()
