# Copyright 2020 Tsinghua SPMI Lab / Tasi, Author: Jingpeng Qin (qinjp91@gmail.com)
# This script realizes a Plan Agent for generating guideline based on user queries and previous actions

import json
import os
from typing import Dict, Optional, Tuple

from dotenv import load_dotenv
from Qwen_Agent.qwen_agent.agents import Assistant


class PlanAgent:
    def __init__(self, mempath):
        load_dotenv(dotenv_path="/home/JingpengQin/deep-interact/code/DI_Agents/.env")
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
        你扮演一个旅行规划智能体，任务是根据<历史计划><有用信息><用户请求>生成新的旅行规划，并判断旅行规划是否完成。
        提示词中包含以下字段：
            <有用信息> 是一些你需要用到的与旅行有关的信息，包括车票、景点列表、酒店信息等。
            <历史计划> 是之前的旅行计划，你需要在它的基础上进行修改，以满足用户需求。
            <用户请求> 是用户的旅行请求，你生成的旅行规划必须符合这个请求。
        你应该按照如下格式返回结果：
            {"Plan":"YourPlan","TaskInstruction":"YourTaskInstruction"}
            - "YourPlan" 是新的旅行计划，包含所有必要的细节。
            - "YourTaskInstruction" 是对下一步规划的指令。可能是"需要获取更多信息"、"需要询问用户详细的请求"、"finished"
            - 注意返回值是一个字符串，不要在头尾加类似于```json的标注符
        你必须遵守的原则：
            - 需要使用景点、酒店、车票、机票等信息时，从<有用信息>中获取，当<有用信息>没有时，
                则需要调用工具获取，你可以在返回的TaskInstruction中标注你的工具调用需求。一定不要凭借记忆或尝试给出结果！
        你应该遵循旅行规划的一般步骤：
            1. 根据用户的请求，查询景点，从景点列表中筛选出比较优秀的，例如评分高、星级高、人气高等等
            2. 获取景点之间辗转的最佳路线，制定旅行路线和时间表
            3. 根据景点的位置，查询酒店信息，筛选出比较优秀的酒店，例如评分高、星级高、人气高、满足用户需要的服务等等
            4. 根据第一天和最后一天的时间安排，查询车票或机票信息，筛选合适的交通工具
        """

        bot = Assistant(
            llm=llm_cfg,
            name="PlanAgent",
            description="Todo",
            system_message=system,
        )

        return bot

    def get_user_question_from_user_agent(
        self, query: Optional[str] = None, Plan: Optional[str] = None
    ) -> None:
        assert query is not None, "Query must not be None"
        with open(self.memory_path, "r") as f:
            memory_content = f.read()
        base_prompt = f"""<历史计划> {Plan}
        <有用信息> {memory_content}
        <用户请求>"""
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
        return response  # json

    def run(self, UserRequest: str, Plan: str, n: int) -> Tuple[str, str]:
        self.get_user_question_from_user_agent(
            UserRequest, Plan
        )  # 先读mp，传给问题组装函数
        response = self.get_response()  # 调用回复函数
        response_dict = json.loads(response["content"])

        NewPlan = response_dict["Plan"]
        TaskInstruction = response_dict["TaskInstruction"]
        return NewPlan, TaskInstruction  # 返回Plan和TaskInstruction
