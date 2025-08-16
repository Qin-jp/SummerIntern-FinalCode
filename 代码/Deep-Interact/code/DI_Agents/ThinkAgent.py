# Copyright 2020 Tsinghua SPMI Lab / Tasi, Author: Jingpeng Qin (qinjp91@gmail.com)
# This script realizes a Think Agent for generating next tasks for ToolAgent based on validation results and PlanAgent's instructions

import json
import os
from typing import Dict, Optional

from dotenv import load_dotenv
from Qwen_Agent.qwen_agent.agents import Assistant


class ThinkAgent:
    def __init__(self):
        load_dotenv(dotenv_path="/home/JingpengQin/deep-interact/code/DI_Agents/.env")

        self.model_name = os.getenv("MODEL_NAME")
        self.model_api_key = os.getenv("API_KEY")
        self.bot = self.init_agent_service()
        self.conversation_history = []
        self.user_query_history = []

        self.Tool_result = None
        self.verify_thought = None

    def init_agent_service(self):
        llm_cfg = {
            "model": self.model_name,
            "model_server": "https://dashscope.aliyuncs.com/compatible-mode/v1",
            # "model_server": "https://api.deepseek.com/v1",
            "api_key": self.model_api_key,
        }
        system = """
        你扮演旅行规划多智能体中的思考智能体，任务是根据<TaskInstruction><ToolUse_result><Verify_thought>生成下一步的具体任务或需求，让ToolAgent去调用工具。
        输入中包含以下字段：
            <TaskInstruction> 是当前的任务指令，可能是"查询某地到某地的车票信息"、"查询某地景点餐厅信息"、"finished"（如果所有任务已经完成则返回finished）等
            <ToolUse_result> 是ToolAgent调用工具的结果，可能是景点、酒店、车票、机票等信息。工具列表如下，只能用以下工具，你无法获取工具调用结果中不存在的信息，禁止在TaskInstruction中提出额外需求。
                · my-12306-mcp-get_current_date：获取当前日期
                · my-12306-mcp-get_tickets_by_cities：获取两个城市的所有车站之间的列车信息
                · my-flight-mcp-get_flight_by_cities：获取两个城市之间的航班信息
                · my-map-mcp-get_weather：获取未来几天的天气预报
                · my-map-mcp-get_hotel_info；获取酒店信息，没有价格和房间数量信息
                · my-map-mcp-get_attraction_info：获取景点或餐厅的信息
                · my-mcp-mcp-get_route：获取景点之间的最优路线规划
            <Verify_thought> 是VerifyAgent对上一次Tool请求结果的判断，看调用的结果是否正常。
        你应该按照如下格式返回结果：
            {"TaskInstruction":"YourTaskInstruction"}
            - "YourTaskInstruction" 是对下一步的具体任务或需求，明确说明调用什么接口进行什么查询。
            - 注意返回值是一个字符串，不要在头尾加类似于```json的标注符
        
        """

        bot = Assistant(
            llm=llm_cfg,
            name="ThinkAgent",
            description="Todo",
            system_message=system,
        )

        return bot

    def get_user_question_from_user_agent(
        self,
        TaskInstruction: Optional[str] = None,
        ToolUse_result: Optional[str] = None,
        Verify_thought: Optional[str] = None,
    ) -> None:
        base_prompt = f"""
        <TaskInstruction> {TaskInstruction}
        <>ToolUse_result> {ToolUse_result}
        <Verify_thought> {Verify_thought}
        请根据以上信息生成下一步的具体任务或需求，让ToolAgent去调用工具。
        """
        self.conversation_history.append({"role": "user", "content": base_prompt})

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

    def run(
        self, TaskInstruction: str, ToolUse_result: str, Verify_thought: str
    ) -> str:
        self.get_user_question_from_user_agent(
            TaskInstruction, ToolUse_result, Verify_thought
        )
        response = self.get_response()
        response_dict = json.loads(response["content"])
        TaskInstruction = response_dict["TaskInstruction"]
        return TaskInstruction
