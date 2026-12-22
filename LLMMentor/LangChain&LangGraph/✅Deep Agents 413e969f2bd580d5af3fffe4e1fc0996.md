# ✅Deep Agents

---

## title: 云效 Thoughts · 企业级知识库
url: [https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6aeb2931a7c8ff0001772677](https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6aeb2931a7c8ff0001772677)
publishedTime:

## ✅Deep Agents

DeepAgents 是 LangChain 官方推出的 **开源 Agent Harness** ，可以理解为“开箱即用的重型 Agent 框架”。它不是替代 LangGraph，也不是单纯的多模型包装，而是把 LangChain 的组件抽象和 LangGraph 的图运行时组合起来，专门面向 **长任务、多步骤、需要规划/记忆/子智能体** 的复杂场景。（ [https://docs.langchain.com/oss/python/deepagents/overview](https://docs.langchain.com/oss/python/deepagents/overview) ）

### 它解决什么问题

普通 `create_agent` 适合轻量工具调用；但遇到研究、编码、长流程编排时，容易出现上下文爆炸、规划混乱、子任务隔离不足等问题。DeepAgents 把这些生产级能力默认集成进来：

- **任务规划** ：内置 `write_todos` ，让 Agent 先把复杂目标拆成可跟踪的子任务。
- **文件系统上下文** ：提供 `read_file` 、 `write_file` 、 `edit_file` 、 `ls` 、 `grep` 等工具，把中间结果卸载到文件，减少上下文窗口压力。
- **子智能体 Subagent** ：通过 `task` 工具派生独立上下文窗口的子 Agent，主 Agent 只回收结果。
- **上下文管理** ：支持历史压缩、工具结果卸载、提示缓存适配，稳定长流程执行。
- **持久化记忆** ：结合 LangGraph Store / Checkpointer，实现跨会话状态和长期记忆。
- **Skills 技能系统** ：按目录加载 `SKILL.md` ，采用渐进式披露，避免一次性塞满系统提示。
- **人机协作** ：可在关键工具调用前暂停，等待人工批准或修改。
- **沙箱与权限** ：支持本地、远程或沙箱后端，并可配置文件读写权限。

你看他集成的这些东西，是不是和agentscope挺像的，其实就是建设了一层Harness。

```
from deepagents import create_deep_agent
from langchain_openai import ChatOpenAI

model = ChatOpenAI(
    model="qwen3.8-flash",
    api_key="sk-078848c8764344caa581bdca22497c52",
    base_url="<https://dashscope.aliyuncs.com/compatible-mode/v1>",
    temperature=0,
)

agent = create_deep_agent(
    model=model,  # 可替换为任意支持工具调用的模型
    system_prompt="你是一个研究助理，可以读写文件、规划任务并调用工具。",
    skills=["./skills"],    # 可选：加载技能目录
)

result = agent.invoke({
    "messages": [{"role": "user", "content": "研究 LangGraph 并写一份 500 字摘要到 summary.md"}]
})
Python
```

以上示例虽然很简单，但是运行会用到写文件的工具，如果有skill的话也能直接用到。运行结果就是会生成一个summary.md的文件，里面是关于langgraph的研究摘要。

通过LangSmith（下一期讲）也能看到他的调用过程，其实是挺长的，中间掉了很多次shell命令的工具：

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1793797016759-08a96a42-39c8-42eb-b2fe-4926613d2696.png)

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1793797016791-ae253cde-543c-4a88-a0bc-ec58671578b7.png)

注意，需要注意，默认情况下会用StateBackend 这个虚拟文件系统，agent 的 write_file 写下的内容只存在 graph 的 state 里，也就是 result\["files"\]。脚本一结束进程退出，这些内容就丢了，所以本地看不到 [summary.md](http://summary.md/)。（ [https://docs.langchain.com/oss/python/deepagents/backends](https://docs.langchain.com/oss/python/deepagents/backends) ）

实际的文件内容在langsmith上可以看到：

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1793797396981-411fa6c2-37d8-46a7-af3d-359565a46707.png)

如果要在本地看见文件，可以改用本地文件系统：

```
from deepagents.backends import FilesystemBackend

agent = create_deep_agent(
    model=model,
    system_prompt="...",
    skills=["./skills"],
    backend=FilesystemBackend(root_dir=".", virtual_mode=True),
)
Python
```

（关于deep agents，它其实和agentscope一样。有很多东西，如果大家感兴趣，可以试着用deep aegnts来把gogo-agent重构成py的，后面看情况，也可能会深入展开再讲讲这个框架）

![](https://g.alicdn.com/aone-tb/thoughts-front/images/no-search-result.c0ec38f7.png)

你可以将零散的思绪与文字先整理为草稿

添加子内容

删除等操作

添加子内容

✅Deep Agents
# ：更多大模型学习资源+V备用fee1024
