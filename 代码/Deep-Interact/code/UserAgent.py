# Copyright 2020 Tsinghua SPMI Lab / Tasi, Author: Jingpeng Qin (qinjp91@gmail.com)
# This script realizes a User Agent for generating questions based on a specified travel guide

from Qwen_Agent.qwen_agent.agents import Assistant
import os
from dotenv import load_dotenv
from typing import Optional, Dict
import re


class UserAgent:
    def __init__(self, guide_file_path):
        load_dotenv(
            dotenv_path="/home/JingpengQin/deep-interact/code/DI_Agents/.env_for_user"
        )

        self.model_name = os.getenv("MODEL_NAME")
        self.model_api_key = os.getenv("API_KEY")
        self.bot = self.init_agent_service()
        self.conversation_history = []
        self.user_query_history = []
        self.current_guide = ""
        with open(guide_file_path, "r") as f:
            self.guide = f.readlines()

    def init_agent_service(self):
        llm_cfg = {
            "model": self.model_name,
            "model_server": "https://dashscope.aliyuncs.com/compatible-mode/v1",
            # "model_server": "https://api.deepseek.com/v1",
            "api_key": self.model_api_key,
        }
        system = """
        你是一名经验丰富的旅行规划师，现在你会拿到一篇攻略，你需要根据这篇攻略向另一名新手旅行规划师进行提问，引导这名旅行规划师生成这篇攻略。
        这样的对话可能会进行多轮，你需要多次提问补充信息与纠错，使另一名旅行规划师的回答与给到的参考攻略尽量接近。
        另外，如果你认为另一名新手规划师的回答已经足够接近参考攻略，那么你就输出“stop”
        """

        bot = Assistant(
            llm=llm_cfg,
            name="UserAgent",
            description="根据给定攻略生成提问",
            system_message=system,
        )

        return bot

    def user_x1_question_prompt(self) -> None:
        full_prompt = f"""
        给定的攻略如下：
        {self.guide}
        请生成相应的问题，只用生成1个问题
        """
        self.conversation_history.append({"role": "user", "content": full_prompt})

    def user_xn_question_prompt(self) -> None:
        full_prompt = f"""
        现在这名新手规划师的回答如下：
        {self.current_guide}
        请生成相应的追问问题，只用生成1个问题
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

    def get_user_question(self, n: int) -> str:
        if n == 1:
            self.user_x1_question_prompt()
            res = self.get_response()
            return res["content"]
        else:
            self.user_xn_question_prompt()
            res = self.get_response()
            return res["content"]

    def get_response_from_TravelAgent(self, current_guide):
        self.current_guide = current_guide

    def strip_think(self, content: str) -> str:
        clean_str = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL)
        return clean_str.strip()
