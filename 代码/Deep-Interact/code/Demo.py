# Copyright 2020 Tsinghua SPMI Lab / Tasi, Author: Jingpeng Qin (qinjp91@gmail.com)
# This script simulates a dialogue between a User Agent and a Travel Agent

from TravelAgent import TravelAgent
from UserAgent import UserAgent


if __name__ == "__main__":
    TA = TravelAgent()
    UA = UserAgent(
        "/home/JingpengQin/travel_guide/final_data/处理结果/北京市旅游攻略/攻略_1797091s2_5日游/攻略_1797091s2_5日游.md"
    )
    for n in range(1, 5):
        xn_question = UA.get_user_question(n)
        print(xn_question)
        if "stop" in xn_question.lower():
            break
        yn = TA.run(xn_question)
        print(yn)
