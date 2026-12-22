# ✅LangChain——对话记忆

---

## title: ✅LangChain——对话记忆 · 云效 Thoughts · 企业级知识库
url: [https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6ae9ca38d31fed00012e084a](https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6ae9ca38d31fed00012e084a)
publishedTime:

## ✅LangChain——对话记忆

前面我们介绍过，LLM本身是无状态的：每次调用只根据当前传入的内容作答，不会自动记得上一句说过什么。所谓"对话记忆"，并不是模型真的拥有了记忆，而是框架把历史消息存下来、在下一次请求前拼进 Prompt、拿到回复后再自动写回历史。LangChain 正是围绕"存储—注入—回写"这一闭环提供了封装。

LangChain 的对话记忆，有三个核心组件，它们分别对应"存储—注入—回写"三件事。

**BaseChatMessageHistory：负责存与取**

对话历史的存储接口，提供读取历史、追加消息、清空历史等能力。开发调试用内存实现，生产环境换成 Redis、文件等持久化实现。它只管"历史放在哪"，不关心怎么用。

|  |  |
| --- | --- |
| 实现类 | 说明 |
| `InMemoryChatMessageHistory` | 内存存储，进程重启后丢失 |
| `RedisChatMessageHistory` | Redis 持久化存储 |
| `PostgresChatMessageHistory` | PostgreSQL 存储 |
| `MongoDBChatMessageHistory` | MongoDB 存储 |
| `FileChatMessageHistory` | 本地文件存储 |

**MessagesPlaceholder：在 Prompt 里留位置**

Prompt 模板需要一个占位符，告诉框架历史消息该插在系统提示与用户当前提问之间。运行时框架会把读取到的历史自动展开填到这里。

**RunnableWithMessageHistory：自动完成读写**

把前两者串起来的包装器。每次调用时，它按会话找到历史、注入占位符、执行链路，再把本轮问答写回历史。业务代码只需传入 session_id，其余全部交给它。

LangChain中的记忆工作方式是：每次调用前，根据 `session_id` 读取历史消息，塞进 Prompt 里的 `MessagesPlaceholder` ；调用结束后，再把本轮用户消息和模型回复写回历史。

```
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_core.chat_history import InMemoryChatMessageHistory
from langchain_openai import ChatOpenAI

model = ChatOpenAI(
    model="qwen3.8-flash",
    api_key="sk-xxxxx",
    base_url="<https://dashscope.aliyuncs.com/compatible-mode/v1>",
    temperature=0,
)

# 1. 定义 Prompt，用占位符给历史消息留位置
prompt = ChatPromptTemplate.from_messages([
    ("system", "你是一个友好的助手。"),
    MessagesPlaceholder(variable_name="history"),
    ("human", "{input}"),
])

chain = prompt | model

# 2. 按 session_id 隔离每个用户的历史
store = {}
def get_history(session_id: str):
    if session_id not in store:
        store[session_id] = InMemoryChatMessageHistory()
    return store[session_id]

# 3. 包装成带记忆的链
chain_with_history = RunnableWithMessageHistory(
    chain, get_history,
    input_messages_key="input", history_messages_key="history",
)

# 4. 调用时传入 session_id
resp = chain_with_history.invoke(
    {"input": "我叫Hollis"},
    config={"configurable": {"session_id": "user_001"}},
)

resp = chain_with_history.invoke(
    {"input": "我叫啥"},
    config={"configurable": {"session_id": "user_001"}},
)

print(resp)

Python
```

一次调用背后会自动走完四步：按 session_id 找到会话历史；把历史注入占位符；执行 Prompt 与模型的组合链；把本轮的用户消息和 AI 回复追加回历史。开发者无需手动拼接字符串，记忆链路完全由框架托管。

除了前面的InMemory的存储实现，Langchain还支持基于Redis的实现、基于本地文件系统的实现等。直接使用RedisChatMessageHistory替换InMemoryChatMessageHistory就行了。

另外，如果是长对话的话，可以自己做窗口记忆、记忆压缩、token阶段等。

其实，一般我们用LangGraph中的checkpointer更多一些。而且官方也是这么建议的，在使用RunnableWithMessageHistory的时候，运行过程会有警告：

> LangChainDeprecationWarning: RunnableWithMessageHistory is deprecated. Use LangGraph's built-in persistence instead.
> 

#### ✅LangGraph——Checkpointer

LangGraph 的 Checkpointer（检查点保存器）负责在图运行过程中，按步骤持久化 Graph State 的快照。之后应用可以读取当前状态、恢复被中断的流程、从失败处继续，或查看过去运行到哪些节点。 可以把它先看成图执行过程

LLMentor

![](https://g.alicdn.com/aone-tb/thoughts-front/images/no-search-result.c0ec38f7.png)

你可以将零散的思绪与文字先整理为草稿

添加子内容

删除等操作

添加子内容
# ：更多大模型学习资源+V备用fee1024
