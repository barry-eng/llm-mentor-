# ✅LangChain——多智能体

---

## title: ✅LangChain——多智能体 · 云效 Thoughts · 企业级知识库
url: [https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6ae863a43fb91800012f6c3c](https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6ae863a43fb91800012f6c3c)
publishedTime:

## ✅LangChain——多智能体

#### ✅Agent常用架构：Multi Agent

多智能体（Multi-Agent）是指由多个Agent组成的系统，这些智能体能够感知环境、做出决策、与其他智能体交互，并协同或竞争以完成特定任务。 前面我们介绍了很多种智能体架构，但是都是单智能体架构，这些单智能体基本能够帮我们解决一些复杂

LLMentor

为什么要用多智能体，什么是多智能体，我们前面讲过了，就不重复讲了。

目前基于LangChain可以实现以下几种多Agent模式：

|  |  |  |
| --- | --- | --- |
| 模式 | 控制流 | 适合情况 |
| Sub Agent | 主 agent 把子 agent 当工具调用，并负责合并结果 | 需要动态委派、多领域协作或隔离长上下文 |
| Handoff 交接 | 工具更新状态，当前角色或可用工具随状态改变 | 多轮客服、分阶段表单、先验证再开放操作 |
| Router 路由 | 独立分类步骤选择一个或多个处理器，再合并结果 | 输入类别清楚；多个来源可独立查询 |
| Skills 技能 | 单个 agent 按需加载专业指令或上下文 | 主要差异是知识或规则，不需要独立 agent 生命周期 |
| 自定义 LangGraph 工作流 | 显式编排 agent 节点和普通 Python 节点 | 有严格业务规则、重试、并行、审核或条件分支 |

### Sub Agent

通过把子 Agent 当作工具构建多智能体，适合快速验证。主 Agent 是“协调者”，子 Agent 各自负责一个领域。

通过tool把一个agent包装成工具，然后再以工具注入的形式给到另一个agent：

```
from langchain.agents import create_agent
from langchain.chat_models import init_chat_model
from langchain.tools import tool
from langchain.messages import HumanMessage
from langchain_openai import ChatOpenAI

model = ChatOpenAI(
    model="qwen3.8-flash",
    api_key="sk-078848c8764344caa581bdca22497c52",
    base_url="<https://dashscope.aliyuncs.com/compatible-mode/v1>",
    temperature=0,
)
@tool
def get_weather(city: str) -> str:
    """查询指定城市的天气"""
    data = {"杭州": "晴，25°C", "北京": "多云，18°C"}
    return data.get(city, f"{city} 天气数据暂缺")

weather_agent = create_agent(
    model=model,
    tools=[get_weather],
    name="weather_expert",
    system_prompt="你是天气专家，只回答天气相关问题，回答要简洁。",
)

@tool
def ask_weather_expert(question: str) -> str:
    """向天气专家咨询天气问题"""
    result = weather_agent.invoke(
        {"messages": [HumanMessage(content=question)]}
    )
    return result["messages"][-1].content

coordinator = create_agent(
    model=model,
    tools=[ask_weather_expert],
    system_prompt=(
        "你是协调助手。用户问到天气时，调用 ask_weather_expert；"
        "其他问题直接回答。"
    ),
)

result = coordinator.invoke({
    "messages": [HumanMessage(content="杭州今天天气怎么样？")]
})
print(result["messages"][-1].content)

Python
```

这里 `weather_agent` 不直接面向用户，而是作为 `coordinator` 的一个工具。

另外几种模式，我们在langgraph中讲，虽然单纯用langchain使用状态变量加循环控制也能实现，但是并不是主流做法。

#### ✅LangGraph——多智能体（Handoff）

LangGraph 里做多智能体，核心就是把每个 Agent 当成图节点，用共享 State 传递上下文，再用边控制路由。 前面介绍了多智能体的几种模式，并讲了langchain的subagent实现方式，这里再介绍下langgraph中

LLMentor

#### ✅LangGraph——多智能体（Router）

LangGraph 里做多智能体，核心就是把每个 Agent 当成图节点，用共享 State 传递上下文，再用边控制路由。 前面介绍了多智能体的几种模式，并讲了langchain的subagent实现方式，这里再介绍下langgraph中

LLMentor

![](https://g.alicdn.com/aone-tb/thoughts-front/images/no-search-result.c0ec38f7.png)

你可以将零散的思绪与文字先整理为草稿

添加子内容

删除等操作

添加子内容
# ：更多大模型学习资源+V备用fee1024
