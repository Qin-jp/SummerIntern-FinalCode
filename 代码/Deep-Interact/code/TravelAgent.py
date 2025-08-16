# Copyright 2020 Tsinghua SPMI Lab / Tasi, Author: Jingpeng Qin (qinjp91@gmail.com)
# This script realizes a Travel Agent for generating travel plans based on user queries by Deep Interact Agents

from DI_Agents.PlanAgent import PlanAgent
from DI_Agents.ThinkAgent import ThinkAgent
from DI_Agents.ToolAgent import ToolAgent
from DI_Agents.VerifyAgent import VerifyAgent
from DI_Agents.AssemblyAgent import AssemblyAgent
import sys


class TravelAgent:
    def __init__(self):
        self.MemoryPath = "/home/JingpengQin/deep-interact/code/DI_Agents/memory.txt"
        self.PlanAgent = PlanAgent(self.MemoryPath)
        self.ThinkAgent = ThinkAgent()
        self.ToolAgent = ToolAgent(self.MemoryPath)
        self.VerifyAgent = VerifyAgent()
        self.AssemblyAgent = AssemblyAgent(self.MemoryPath)
        self.Plan = ""
        self.n = 1

    def run(self, UserRequest: str) -> str:
        print("\nPlanAgent")
        self.Plan, TaskInstruction = self.PlanAgent.run(UserRequest, self.Plan, self.n)

        print("Plan:", self.Plan, "\nTaskInstruction:", TaskInstruction)
        while TaskInstruction != "finished":
            ToolUse_result = ""
            Verify_thought = ""
            Verify_result = "No"
            while Verify_result == "No":
                print("\nThinkAgent")
                TaskInstruction = self.ThinkAgent.run(
                    TaskInstruction, ToolUse_result, Verify_thought
                )
                print("TaskInstruction(Updated):", TaskInstruction)
                print("\nToolAgent")
                ToolUse_result, mcp_calls = self.ToolAgent.run(TaskInstruction)
                print("ToolUse_result:", ToolUse_result, "\nmap_calls:", mcp_calls)
                print("\nVerifyAgent")
                Verify_result, Verify_thought = self.VerifyAgent.run(
                    TaskInstruction, mcp_calls
                )
                print(
                    "Verify_result:", Verify_result, "\nVerify_thought:", Verify_thought
                )
            self.n = self.n + 1
            print("\nPlanAgent")
            self.Plan, TaskInstruction = self.PlanAgent.run(
                UserRequest, self.Plan, self.n
            )
            print(
                "Plan(Updated)",
                self.Plan,
                "\nTaskInstruction(Updated):",
                TaskInstruction,
            )
        print("\nAssemblyAgent")
        SysResponse = self.AssemblyAgent.run(UserRequest, self.Plan)
        print(f"SysResponse:{SysResponse}")
        return SysResponse


if __name__ == "__main__":

    original_stdout = sys.stdout  # 备份原始输出

    f = open("/home/JingpengQin/deep-interact/code/TravelAgentlog.txt", "w")
    sys.stdout = f  # 重定向所有 print 到文件
    print("开始写入文件：")

    TA = TravelAgent()
    res = TA.run("给我规划一个上海2日游")
    f.close()
    # 恢复原始输出
    sys.stdout = original_stdout
    print("恢复输出到控制台")

    print(res)
