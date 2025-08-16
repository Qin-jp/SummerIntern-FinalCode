# Deep-Interact 框架

## 原始目录
> 原始文件夹位于<br>
>/home/JingpengQin/deep-interact

## code/DI_Agents文件夹

代码在使用的时候需要 QwenAgent 的仓库代码，使用方法见QwenAgent的仓库，将 Qwen-Agnet 文件夹放在 code 文件夹下即可。

注意 Qwen-Agent 文件夹要重命名为 Qwen_Agent，而且需要增加一个__init__.py 的空文件，Deep-Interact 框架是将 Qwen_Agent 作为一个包使用的。

> DI_Agent 文件夹中包含 Deep-Interact 框架的 5 个 Agnet，每个 Agent 的作用和具体的工作流程如下：

> PlanAgent：规划任务流程 <br>
> ThinkAgent：动态调整任务理解 <br>
> ToolAgent：检索与生成 <br>
> VerifyAgent：结果验证 <br>
> AssemblyAgent：响应组装

伪代码如下：

```c++
//用户发出：UserRequest，希望系统返回 SysResponse。
//系统设计如下（推理过程）：

// 初始化
Plan = NULL; // 记录当前plan
Memory = NULL; // 记录当前阶段性结果
n=1; // 当前步骤

// PlanAgent 面对UserRequest、当前plan、当前memory 与 当前步骤 n，
// 更新Plan, 并发出当前步骤要执行的任务TaskInstruction (including prompt and current request)
Plan, TaskInstruction= PlanAgent(UserRequest, Plan, Memory, n);

while ( TaskInstruction != finished )
{
	Tool_result = NULL;
	Verify_thought = NULL;
	do
	{
		// 接到当前任务后，结合当前局面Tool_result，自己再理解一遍，更新认识
		TaskInstruction = ThinkAgent(TaskInstruction, Tool_result,  Verify_thought);

		// Retrieve (including tool use) and generate (including citation)
		// Memory 作为 local KB，供ToolAgent调用
		// 一次工具调用，Search/Retrieve都视为工具调用，均是retrieve necessary information
		Tool_result = ToolAgent(TaskInstruction, Memory);

		// 相当于给了Problem, Solution，反思，输出Yes / No
		// 参考 2408_deepmind_Generative verifiers Reward modeling as next-token prediction
		Verify_result, Verify_thought = VerifyAgent(TaskInstruction, Tool_result);

		//Append Tool_result to Memory; 写清是Plan的哪一步生成的；
	} while (Verify_result == No)

	UserFeedback; // Optional

	n++;
	Plan, TaskInstruction= PlanAgent(UserRequest, Plan, Memory, n, [UserFeedback]);
}

SysResponse = AssemblyAgent(Plan, Memory);

```


## code文件夹下的其他文件
> TravelAgent.py

整合DI_Agents中的5个Agent完成任务流

> UserAgent.py

根据用户攻略生成TravelAgent需要的问题，并根据回答给出追问的问题，引导TravelAgent向参考攻略修正。

> Demo.py

整合TravelAgent和UserAgent，实现简单的多轮对话