# ✅LangChain——大模型调用

---

## title: ✅LangChain——大模型调用 · 云效 Thoughts · 企业级知识库
url: [https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6ad721a0c71a890001d56aec](https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6ad721a0c71a890001d56aec)
publishedTime:

## ✅LangChain——大模型调用

直接调用模型 API，通常要自行处理消息格式、模型差异、工具调用、结构化解析、重试和流程状态。

LangChain 提供一组统一的模型与工具接口，以及构建 Agent 的高层 API；一般会配合LangGraph以及LangSmith使用。LangGraph 则负责更细粒度、可持久化的流程编排。LangSmith 可用于跟踪和评估运行结果。

（前面我们介绍过langchain4j，再看langchain就很容易了，只是java和py的语法不同而已）

### 安装和最小调用

LangChain 将集成拆成不同的 Python 包：langchain提供框架能力， `langchain-openai` 提供 OpenAI 兼容的模型适配器。其它模型供应商通常也有自己的集成包。

```
python -m venv .venv
source .venv/bin/activate
pip install langchain-openai langchain
Plain Text
```

```
//llm_call.py

import os
from langchain_openai import ChatOpenAI

model = ChatOpenAI(
    model="qwen3.8-flash",
    api_key="sk-xxx",
    base_url="<https://dashscope.aliyuncs.com/compatible-mode/v1>",
    temperature=0,
)

response = model.invoke("用一句话解释什么是 LangChain。")
print(response.content)
Python
```

运行代码：

```
python llm_call.py
Plain Text
```

`invoke()` 是同步调用；异步程序可用 `await model.ainvoke(...)` 。模型通常返回 `AIMessage` ，文本在 `.content` 中，元信息和工具调用结果也可能在消息的其它字段中。LangChain 的模型接口既能单独做抽取、分类等任务，也能放进 Agent 循环里。

### Prompt 与消息

对话模型接收带角色的消息，而不只是单一字符串。常见角色包括 `system` 、 `human` 和 `ai` 。当提示需要重复使用或包含变量时，可以使用模板：

```
from langchain_core.prompts import ChatPromptTemplate

prompt = ChatPromptTemplate.from_messages([
    ("system", "你是一个简洁的中文技术助手。请用{language}回答。"),
    ("human", "{question}"),
])

messages = prompt.invoke({
    "language": "日语",
    "question": "LangChain 的模型适配器解决什么问题？",
})
response = model.invoke(messages)
print(response.content)

Python
```

### 结构化输出

业务代码若需要 JSON 字段，直接从自由文本里用正则截取容易出错。定义 Pydantic 模型，再通过 `with_structured_output()` 要求模型按该结构返回：

```
from pydantic import BaseModel, Field

class Expense(BaseModel):
    category: str = Field(description="费用类别")
    amount: float = Field(description="金额")
    confidence: float = Field(ge=0, le=1)

extractor = model.with_structured_output(Expense)
expense = extractor.invoke("住宿费用 680 元")
print(expense.category, expense.amount, expense.confidence)

Python
```

需要注意，模型供应商和指定策略会影响结构化输出的实现方式；即便解析成 Pydantic 对象，也要做业务校验、处理空值与模型错误，不能把 schema 校验等同于事实正确。

### 流式输出

普通 `invoke()` 会等模型完成后才返回； `stream()` 则逐块产出模型回复。异步服务（如 FastAPI）优先用 `astream()` ：

同步流式。会阻塞当前线程；模型没返回下一块内容时，程序会在这里等待；

```
for chunk in model.stream("介绍一下 LangChain"):
    print(chunk.content, end="", flush=True)
Python
```

流式输出：异步流式。不会阻塞整个事件循环，等待模型返回时可以处理其他任务；

```
import asyncio

async def main():
    # async for 必须写在 async def 定义的异步函数内部，不能直接放在脚本的顶层作用域里运行。
    async for chunk in model.astream("介绍一下 LangChain"):
        print(chunk.content, end="", flush=True)

asyncio.run(main())

Python
```

Steam方式把内容逐段推给前端（例如 SSE 或 WebSocket），减轻用户等待完整回答的感受。

### 工具调用

工具是有明确输入和输出的 Python 函数。类型标注定义参数 schema，文档字符串帮助模型理解工具何时适用：

```
from langchain.tools import tool

@tool
def lookup_policy(city: str) -> str:
    """查询员工在指定城市的差旅住宿限额。"""
    # 实际项目中这里调用数据库或规则服务
    return f"在 {city} 的住宿限额：800 元/晚"
Python
```

单独对模型 `bind_tools()` ，模型只会返回一个“想调用哪个工具、传什么参数”的请求；应用仍要执行工具并把结果交回模型。

可以靠Agent管理这个循环，就是所谓的react了。当前 LangChain 1.x 可用 `create_agent()`

```
from langchain.agents import create_agent

agent = create_agent(
    model=model,
    tools=[lookup_policy],
    system_prompt="根据差旅政策回答问题。需要查询限额时使用工具。",
)

result = agent.invoke({
    "messages": [{"role": "user", "content": "我在成都出差，住宿限额是多少？"}]
})
print(result["messages"][-1].content)

Python
```

完整代码：

```
import os
from langchain_openai import ChatOpenAI

model = ChatOpenAI(
    model="qwen3.8-flash",
    api_key="sk-xxx",
    base_url="<https://dashscope.aliyuncs.com/compatible-mode/v1>",
    temperature=0,
)

response = model.invoke("用一句话解释什么是 LangChain。")
print(response.content)

## 使用模板
# from langchain_core.prompts import ChatPromptTemplate

# prompt = ChatPromptTemplate.from_messages([
#     ("system", "你是一个简洁的中文技术助手。请用{language}回答。"),
#     ("human", "{question}"),
# ])

# messages = prompt.invoke({
#     "language": "日语",
#     "question": "LangChain 的模型适配器解决什么问题？",
# })
# response = model.invoke(messages)
# print(response.content)

## 结构化输出
# from pydantic import BaseModel, Field

# class Expense(BaseModel):
#     category: str = Field(description="费用类别")
#     amount: float = Field(description="金额")
#     confidence: float = Field(ge=0, le=1)

# extractor = model.with_structured_output(Expense)
# expense = extractor.invoke("住宿费用 680 元")
# print(expense.category, expense.amount, expense.confidence)

## 流式输出：同步流式。会阻塞当前线程；模型没返回下一块内容时，程序会在这里等待；
# for chunk in model.stream("介绍一下 LangChain"):
#     print(chunk.content, end="", flush=True)

## 流式输出：异步流式。不会阻塞整个事件循环，等待模型返回时可以处理其他任务；
# import asyncio

# async def main():
#     # async for 必须写在 async def 定义的异步函数内部，不能直接放在脚本的顶层作用域里运行。
#     async for chunk in model.astream("介绍一下 LangChain"):
#         print(chunk.content, end="", flush=True)

# asyncio.run(main())

## 工具调用

# from langchain.tools import tool

# @tool
# def lookup_policy(city: str) -> str:
#     """查询员工在指定城市的差旅住宿限额。"""
#     # 实际项目中这里调用数据库或规则服务
#     return f"在 {city} 的住宿限额：800 元/晚"

# from langchain.agents import create_agent

# agent = create_agent(
#     model=model,
#     tools=[lookup_policy],
#     system_prompt="根据差旅政策回答问题。需要查询限额时使用工具。",
# )

# result = agent.invoke({
#     "messages": [{"role": "user", "content": "我在成都出差，住宿限额是多少？"}]
# })
# print(result["messages"][-1].content)

Plain Text
```

![](https://g.alicdn.com/aone-tb/thoughts-front/images/no-search-result.c0ec38f7.png)

你可以将零散的思绪与文字先整理为草稿

添加子内容

删除等操作

添加子内容
# ：更多大模型学习资源+V备用fee1024
