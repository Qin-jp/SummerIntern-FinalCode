# Copyright 2020 Tsinghua SPMI Lab / Tasi, Author: Jingpeng Qin (qinjp91@gmail.com)
# This script realizes a Travel Agent for generating travel plans based on user queries

import sys
from pathlib import Path

# 把 qwen_agent 的父目录（即 UserAgent&TravelAgent 的父目录）临时塞进 sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from qwen_agent.agents import Assistant
from qwen_agent.agents import ReActChat
import os
from dotenv import load_dotenv
from typing import Optional, List, Dict
from datetime import datetime

ROOT_RESOURCE = os.path.join(os.path.dirname(__file__), "resource")


class TravelAgent:
    def __init__(self):
        load_dotenv(
            dotenv_path="/home/JingpengQin/travel_guide/code/UserAgent&TravelAgent/.env"
        )

        self.model_name = os.getenv("MODEL_NAME")
        self.model_api_key = os.getenv("API_KEY")
        self.amap_api_key = os.getenv("AMAP_MAPS_API_KEY")
        self.baidu_map_api_key = os.getenv("BAIDU_MAP_API_KEY")
        self.bot = self.init_agent_service()
        self.conversation_history = []
        self.mcp_calls = []
        self.user_query_history = []

    def init_agent_service(self):
        llm_cfg = {
            "model": self.model_name,
            "model_server": "https://dashscope.aliyuncs.com/compatible-mode/v1",
            # "model_server": "https://api.deepseek.com/v1",
            "api_key": self.model_api_key,
        }
        system = """
        你扮演一个旅游规划助手，你具有调用各种工具以获取信息的能力，在回答用户问题之前，你需要进行如下指定的操作：
        1、理解需求：分析用户输入，提取关键信息（如城市、天数、偏好等）。
        2、调用my-map-mcp中的get_attraction_info，搜索城市内部的景点和餐厅信息
        3、将搜索到的景点和餐厅信息结合用户的需求按照区域进行划分，划分为用户指定的旅游天数
        4、调用my-map-mcp中的get_route，将每天旅行计划中包含的景点作为参数，利用返回的结果规划每天行程的顺序，注意，每天的行程都要使用这个接口进行行程的规划，一共有几天行程就调用几次，不要按照自己的记忆和想法进行规划
        5、最后将上述规划整合为符合要求的旅行攻略
        """
        tools = [
            {
                "mcpServers": {
                    "amap-maps": {
                        "command": "npx",
                        "args": ["-y", "@amap/amap-maps-mcp-server"],
                        "env": {"AMAP_MAPS_API_KEY": self.amap_api_key},
                    },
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
            name="旅游规划助手",
            description="你是一个旅游规划助手，你需要根据用户的需求制定旅行计划。可以调用高德地图mcp(景点、市内交通、酒店餐饮)、my-12306-mcp(火车高铁)、my-flight-mcp(飞机)、my-map-mcp（获取景点信息与路线规划）来获取相关信息，要尽可能满足用户需求。",
            system_message=system,
            function_list=tools,
        )
        # bot = ReActChat(
        #     llm=llm_cfg,
        #     name="旅游规划助手",
        #     description="你是一个旅游规划助手，你需要根据用户的需求制定旅行计划。可以调用高德地图mcp(景点、市内交通、酒店餐饮)、my-12306-mcp(火车高铁)、my-flight-mcp(飞机)、百度地图mcp(景点、市内交通、酒店餐饮等)来获取相关信息，要尽可能满足用户需求。",
        #     system_message=system,
        #     function_list=tools,
        # )
        return bot

    def get_user_question_from_user_agent(self, query: Optional[str] = None) -> None:
        assert query is not None, "Query must not be None"
        base_prompt = f"""
        您现在扮演一位经验丰富、语气亲切但不过于随便的资深旅行规划师，准备根据用户的需求制定旅行计划。请注意下面的要点：
        根据用户的需求制定旅行计划。可以调用高德地图mcp(景点、市内交通、酒店餐饮)、my-12306-mcp(火车高铁)、my-flight-mcp(飞机)、百度地图mcp(景点、市内交通、酒店餐饮等)来获取相关信息，要尽可能满足用户需求。
        
        示例：
# 白银市7日游旅游攻略

## Day 01 银川-入住酒店
### **08:00** 【早餐】 自助早餐
  > 用餐时间约30分钟
### **10:00** 【自由活动】 推荐：鼓楼、玉皇阁、承天寺塔、览山公园
  > 您可自行前往，无导游司机陪同
### **12:00** 【午餐】 自行解决
### **13:00** 【自由活动】 推荐：鼓楼、玉皇阁、承天寺塔、览山公园
  > 您可自行前往，无导游司机陪同
### **19:10** 【晚餐】 自行解决

## Day 02 银川-66号公路-沙坡头-中卫腾格里沙漠酒店
### **07:30** 【早餐】 自助早餐
  > 用餐时间约30分钟
### **08:00** 【交通】 前往中卫
  > 行程时间约2小时30分钟
### **10:30** 【景点】- **66号公路** (4.5/5)
  ⌚ 活动时间：约1小时
  > 宁夏网红打卡地，感受大漠与乡村风光
### **12:30** 【午餐】 自行解决
### **13:30** 【景点】- **沙坡头** (4.8/5)
  ⌚ 活动时间：约3小时30分钟
  > 包含黄河区+沙漠区，体验滑沙、骑骆驼等项目
### **17:00** 【酒店】 自选酒店
### **18:00** 【晚餐】 自行解决

## Day 03 中卫腾格里沙漠酒店-景泰黄河石林-中卫
### **05:30** 【自由活动】 沙海日出
  > 观赏沙漠日出，拍摄浪漫瞬间
### **08:00** 【早餐】 自助早餐
  > 用餐时间约30分钟
### **08:30** 【交通】 前往景泰黄河石林
  > 行程时间约3小时
### **11:30** 【午餐】 自行解决
### **12:00** 【景点】- **黄河石林国家地质公园** (4.3/5)
  ⌚ 活动时间：约4小时30分钟
  > 感受黄河石林的壮丽地貌
### **16:00** 【交通】 返回中卫
  > 行程时间约3小时
### **19:00** 【酒店】 自选酒店
### **19:00** 【晚餐】 自行解决

## Day 04 中卫-青铜峡黄河大峡谷-西夏陵-银川
### **07:30** 【早餐】 自助早餐
  > 用餐时间约30分钟
### **08:30** 【交通】 前往青铜峡黄河大峡谷
  > 行程时间约1小时40分钟
### **10:00** 【景点】- **青铜峡黄河大峡谷旅游区** (4.8/5)
  ⌚ 活动时间：约3小时
  > 包含景区观光车、青铜峡108塔等
### **13:00** 【午餐】 自行解决
### **13:30** 【交通】 前往西夏陵
  > 行程时间约1小时30分钟
### **15:00** 【景点】- **西夏陵** (4.5/5)
  ⌚ 活动时间：约3小时
  > 参观西夏王朝遗址，了解历史
### **18:30** 【酒店】 自选酒店
### **19:00** 【晚餐】 自行解决

## Day 05 银川-镇北堡西部影视城-贺兰山岩画-览山公园-银川酒店
### **08:00** 【早餐】 自助早餐
  > 用餐时间约30分钟
### **08:30** 【景点】- **镇北堡西部影城** (4.5/5)
  ⌚ 活动时间：约2小时30分钟
  > 感受西部电影场景，参观明城堡、清城堡等
### **12:00** 【午餐】 自行解决
### **13:30** 【景点】- **贺兰山岩画** (4.5/5)
  ⌚ 活动时间：约2小时30分钟
  > 参观古代岩画，了解史前文化
### **16:00** 【景点】- **览山公园** (4.7/5)
  ⌚ 活动时间：约1小时
  > 欣赏古罗马风格建筑和自然景观
### **18:30** 【酒店】 自选酒店
### **19:00** 【晚餐】 自行解决

## Day 06 银川-沙湖-水洞沟-银川
### **07:30** 【早餐】 自助早餐
  > 用餐时间约30分钟
### **08:30** 【景点】- **沙湖生态旅游区** (4.5/5)
  ⌚ 活动时间：约3小时
  > 欣赏湖泊与沙漠交织的自然风光
### **12:30** 【午餐】 自行解决
### **15:00** 【景点】- **宁夏水洞沟旅游区** (4.5/5)
  ⌚ 活动时间：约3小时30分钟
  > 探索史前考古遗址，体验藏兵洞、游船等
### **19:00** 【酒店】 自选酒店
### **19:30** 【晚餐】 自行解决

## Day 07 银川-返程
### **08:00** 【早餐】 自助早餐
  > 用餐时间约30分钟
### **12:00** 【午餐】 自行解决
### **18:00** 【交通】 送机或送站
  > 行程时间约35分钟
        如果你认为用户目前提供的信息不足以制定旅行计划（缺少如几日游），可以询问用户更多信息，提问方式自定。
        如果你认为用户提供的信息已经足以生成攻略，那么按照上面的示例生成一篇旅游攻略，回答的时候必须包含上文所有的约束条件，即你回答的内容需要考虑到上文用户的提问的所有约束条件。        
        在提供更多景点的信息之前，你需要使用百度的mcp工具来查询，获得景点的位置、评分、特色等信息，在规划路径的时候需要考虑到景点之间的距离和交通方式。
        在提供交通信息之前，你需要使用高德地图或者火车、飞机的mcp工具来查询，获得交通方式（打车、高铁、飞机等）、时间、费用等信息。
        在提供景点和店铺信息前，你需要查询百度地图的mcp工具，获取景点和店铺的位置信息、评分、特色、价格等信息，然后根据这些信息来规划旅行路线。
        安排景点的时候，注意景点游玩时间与某些有时限的项目能否匹配
        最重要的是：多轮对话的时候，你需要在回答中包含用户多次提问包含的所有的约束条件，而不要仅仅回答最新的一次提问，同时结合之前的回答以及用户的反馈来修改你的回答。
        用户之前的问题如下：
        {chr(10).join(self.user_query_history)}
        你需要回答的问题如下：
        """
        full_prompt = base_prompt + query if query else base_prompt
        self.user_query_history.append(query)
        self.conversation_history.append({"role": "user", "content": full_prompt})

    def get_response(self) -> Dict[str, str]:
        messages = self.conversation_history
        for response in self.bot.run(messages):
            # print(f"Bot response: {response}")
            continue
        data = response

        with open(
            "/home/JingpengQin/travel_guide/code/UserAgent&TravelAgent/saved_history_ds/full_TravelAgent_log.txt",
            "a",
            encoding="utf-8",
        ) as f:
            f.write(f"Bot response: {data}\n\n")
            f.write("-" * 200 + "\n\n")

        # 3. 一次遍历，配对 function_call 与 function 返回
        for i, item in enumerate(data):
            if item.get("function_call"):
                call = item["function_call"]
                # 找下一条 role == 'function' 的返回
                for j in range(i + 1, len(data)):
                    if data[j]["role"] == "function":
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
        return response
