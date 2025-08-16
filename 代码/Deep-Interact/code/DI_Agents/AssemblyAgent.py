# Copyright 2020 Tsinghua SPMI Lab / Tasi, Author: Jingpeng Qin (qinjp91@gmail.com)
# This script realizes an Assembly Agent for assembling a complete travel guide based on user queries and previous actions

from Qwen_Agent.qwen_agent.agents import Assistant
import os
from dotenv import load_dotenv
from typing import Optional, Dict
import re


class AssemblyAgent:
    def __init__(self, mempath):
        load_dotenv(dotenv_path="/home/JingpengQin/deep_interact/code/DI-Agents/.env")

        self.model_name = os.getenv("MODEL_NAME")
        self.model_api_key = os.getenv("API_KEY")
        self.bot = self.init_agent_service()
        self.conversation_history = []
        self.user_query_history = []
        self.current_plan = None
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
        你是一名旅行规划师，你需要根据前序步骤生成的基础行动计划和前序步骤生成的行动的结果，根据用户的请求生成一份完整清晰的旅行攻略。
        """

        bot = Assistant(
            llm=llm_cfg,
            name="AssemblyAgent",
            description="组装完整的攻略",
            system_message=system,
        )

        return bot

    def get_user_question(
        self,
        query: Optional[str] = None,
        Plan: Optional[str] = None,
        memory: Optional[str] = None,
    ) -> None:
        base_prompt = f"""
        你需要根据下列行动计划和之前步骤生成的行动结果生成一份完整清晰的旅行攻略。
        你需要参考之前步骤生成的行动的计划如下：
        {Plan}
        你需要参考的之前步骤生成的行动结果如下：
        {memory}
        """
        full_prompt = base_prompt + query if query else base_prompt
        self.user_query_history.append(query)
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

    def run(self, UserRequest, Plan: str) -> str:
        with open(self.memory_path, "r") as f:
            memory = f.readlines()
        self.get_user_question(UserRequest, Plan, memory)
        assembled_guide = self.get_response()
        return assembled_guide["content"]

    def strip_think(self, content: str) -> str:
        clean_str = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL)
        return clean_str.strip()
