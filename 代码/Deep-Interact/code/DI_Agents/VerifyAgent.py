# Copyright 2020 Tsinghua SPMI Lab / Tasi, Author: Jingpeng Qin (qinjp91@gmail.com)
# This script realizes a Verify Agent for verifying tool calls and results based on ToolAgent's results

from Qwen_Agent.qwen_agent.agents import Assistant
import os
from dotenv import load_dotenv
from typing import Optional, Dict, Tuple
import re
import json


class VerifyAgent:
    def __init__(self):
        load_dotenv(dotenv_path="/home/JingpengQin/deep-interact/code/DI_Agents/.env")

        self.model_name = os.getenv("MODEL_NAME")
        self.model_api_key = os.getenv("API_KEY")
        self.bot = self.init_agent_service()
        self.conversation_history = []
        self.user_query_history = []
        self.tool_result = None

    def init_agent_service(self):
        llm_cfg = {
            "model": self.model_name,
            "model_server": "https://dashscope.aliyuncs.com/compatible-mode/v1",
            # "model_server": "https://api.deepseek.com/v1",
            "api_key": self.model_api_key,
        }
        system = """
        你是一名旅行规划师，需要根据之前给定的工具调用的指示和工具调用的结果判断生成的工具调用请求和工具调用的结果是否符合要求
        输出格式要求必须要json格式，其中包含键值对：
        key:"VerifyResult",   value:"Yes"或者"No"
        key:"VerifyThought",  value:你给出VerifyResult的理由，你认为工具调用是否满足了工具调用的指示，以及你认为工具调用的结果是否存在明显的异常。
        """

        bot = Assistant(
            llm=llm_cfg,
            name="VerifyAgent",
            description="检测工具调用的结果",
            system_message=system,
        )

        return bot

    def get_user_question(
        self,
        TaskInstruction: Optional[str] = None,
        ToolUse_result: Optional[str] = None,
    ) -> None:
        full_prompt = f"""
        工具调用的指示如下：
        {TaskInstruction}
        工具调用的结果如下：
        {ToolUse_result}
        你需要根据之前给定的工具调用的指示和工具调用的结果判断生成的工具调用请求和工具调用的结果是否符合要求，严格按照规定的格式进行输出
        """
        self.conversation_history.append({"role": "user", "content": full_prompt})

    def get_response(self) -> Dict[str, str]:
        messages = self.conversation_history
        for response in self.bot.run(messages):
            # print(f"Bot response: {response}")
            continue

        if response and isinstance(response, list):
            # 如果 response 是 list，取最后一个
            response = response[-1]
        if isinstance(response, dict):
            self.conversation_history.append(response)
        return response

    def run(self, TaskInstruction: str, ToolUse_result: str) -> Tuple[str, str]:
        self.get_user_question(TaskInstruction, ToolUse_result)
        res = self.get_response()
        res = self.strip_json(res["content"])
        VerifyDict = json.loads(res)
        return VerifyDict["VerifyResult"], VerifyDict["VerifyThought"]

    def strip_think(self, content: str) -> str:
        clean_str = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL)
        return clean_str.strip()

    def strip_json(self, content: str) -> str:
        """
        从内容中提取 JSON 代码块内容
        处理以下格式：
        ```json
        {...}
        ```
        或
        ```
        {...}
        ```
        """
        # 尝试匹配带json标记的代码块
        json_match = re.search(r"```json\n(.*?)\n```", content, re.DOTALL)
        if json_match:
            return json_match.group(1).strip()

        # 尝试匹配不带标记的代码块
        plain_match = re.search(r"```\n(.*?)\n```", content, re.DOTALL)
        if plain_match:
            return plain_match.group(1).strip()

        # 如果没有代码块，返回原内容
        return content.strip()
