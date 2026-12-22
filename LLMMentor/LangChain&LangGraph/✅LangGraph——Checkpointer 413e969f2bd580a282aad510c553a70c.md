# ✅LangGraph——Checkpointer

---

## title: 云效 Thoughts · 企业级知识库
url: [https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6ae86327a7c8ff000174b7a3](https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6ae86327a7c8ff000174b7a3)
publishedTime:

## ✅LangGraph——Checkpointer

LangGraph 的 Checkpointer（检查点保存器）负责在图运行过程中，按步骤持久化 Graph State 的快照。之后应用可以读取当前状态、恢复被中断的流程、从失败处继续，或查看过去运行到哪些节点。

可以把它先看成图执行过程的“可恢复存档”：

```
Graph State + 当前执行位置
          ↓ 每个 super-step 保存
      Checkpointer
          ↓ 按 thread_id 读回
继续运行 / 查看状态 / 恢复中断

Plain Text
```

Checkpointer 不替代业务数据库。它保存的是图继续执行所需的流程状态；

他类似于agentscope-java 中的agentstate、或者spring ai中的chatMemory。

### thread 与 checkpoint

- `thread_id` 是一条长期流程的标识。相同 `thread_id` 的多次调用属于同一条线程，LangGraph 会读取并继续这条线程的状态；新 ID 则创建另一条独立线程。
- **checkpoint** 是线程在某个图步骤边界上的状态快照。一次流程执行通常会生成多个 checkpoint。
- **super-step** 是图的一轮调度：该轮计划执行的节点会在这一轮运行（可能并行）。LangGraph 通常在 super-step 边界保存完整状态快照，并另外保存节点执行产生的中间 writes，用于失败恢复。

一个 `thread_id` 下可以有多个 checkpoint；一个 checkpoint 不是一条用户消息，也不等于完整业务记录。

### 为什么要用 Checkpointer

Checkpointer 常用于 HITL、需要恢复的长流程和 Agent 对话；纯粹的一次性、无状态小流程可以不使用它。

#### ✅LangGraph——Human-in-the-Loop

Human-in-the-Loop（HITL，人机协同）是让工作流在需要人判断的地方暂停，等待外部答复后再继续。典型场景包括审批、内容审核、数据纠错、低置信度结果确认和有副作用操作的授权 LangGraph 的核心机制 interrupt

LLMentor

1. **中断后恢复** ：图在 `interrupt()` 等待人工输入时保存状态，用户应答后从原流程继续。
2. **故障恢复** ：如果一个 super-step 的并行节点中部分成功、部分失败，LangGraph 可以利用已保存的节点写入，避免重跑所有已成功节点。
3. **读取流程状态** ：可以用 `get_state()` / `aget_state()` 检查当前状态、下一步节点和中断信息。
4. **查看历史和调试** ：可以读取历史 checkpoint，比较图在不同步骤的状态。根据历史 checkpoint 做 replay 或 fork 时，后续节点可能再次调用模型或外部 API，要考虑副作用与幂等性。
5. **线程内短期记忆** ：对话 Agent 可以把消息历史放进 Graph State，并靠同一 `thread_id` 延续对话。

### 基于内存保存器理解 thread

下面的 `InMemorySaver` 是比较简单的一种checkpointer实现，基于内存做存储的。只要保存器对象还在，就可以按 `thread_id` 保存和读取 Graph State，并让不同 thread 相互隔离：

```
from typing import Annotated
from typing_extensions import TypedDict
from operator import add

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver

class ChatState(TypedDict):
    messages: Annotated[list, add]

def chat_node(state: ChatState) -> ChatState:
    user_input = state["messages"][-1] if state["messages"] else ""
    return {
        "messages": [f"AI 回复: 我收到了你的消息：{user_input}"]
    }

builder = StateGraph(ChatState)
builder.add_node("chat", chat_node)
builder.add_edge(START, "chat")
builder.add_edge("chat", END)

checkpointer = InMemorySaver()
graph = builder.compile(checkpointer=checkpointer)
# graph = builder.compile()

config = {"configurable": {"thread_id": "user-001"}}

result = graph.invoke(
    {"messages": ["你好，我叫小明"]},
    config=config,
)
print(result)

result = graph.invoke(
    {"messages": ["我叫什么？"]},
    config=config,
)
print(result)

Python
```

同一个 `thread_id` 让 LangGraph 加载该线程已有的 checkpoint；新输入如何应用到现有 State，还要看本次调用和每个 state channel 的 reducer 语义。需要完全独立的新流程时使用新 `thread_id` ；要继续被中断的流程时，应通过 `Command(resume=...)` 恢复。不要把“同一线程”误解为“每次传入的新初始字典都会自动追加到旧 state”。 `InMemorySaver` 把数据放在进程内存中，进程重启后 checkpoint 丢失，因此不能用来验证生产环境的重启恢复能力。

### 持久化保存器

LangGraph 有不同后端的 Checkpointer。常见选择包括：

|  |  |  |
| --- | --- | --- |
| 后端 | 适合场景 | 注意点 |
| InMemorySaver | 教程、单测、短暂实验 | 进程重启即丢失 |
| AsyncSqliteSaver | 本地开发、单实例服务 | SQLite 文件持久化；需要管理连接生命周期 |
| AsyncPostgresSaver | 生产部署或多个应用实例共享 checkpoint | 需要可靠的数据库连接池、初始化和迁移管理 |

同步图运行可以使用同步保存器，异步图运行（ `ainvoke` / `astream` ）应使用对应异步保存器。以下示例按项目的生命周期方式打开 `AsyncSqliteSaver` ：

```
import aiosqlite
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

async with aiosqlite.connect("checkpoints.sqlite") as conn:
    checkpointer = AsyncSqliteSaver(conn)
    await checkpointer.setup()
    graph = builder.compile(checkpointer=checkpointer)

    config = {"configurable": {"thread_id": "report-123"}}
    result = await graph.ainvoke(initial_state, config)

Python
```

### Checkpointer、Store 和业务数据库的区别

|  |  |  |
| --- | --- | --- |
| 存储 | 主要作用 | 数据范围 |
| Checkpointer | 保存某条图线程的运行状态和 checkpoint 历史 | 一个 `thread_id` 的多次运行 |
| LangGraph Store | 保存应用定义的长期资料，例如用户偏好 | 跨线程/跨会话 |
| 业务数据库 | 保存报销单、员工、审批、审计和幂等键等业务事实 | 由业务主键与租户模型决定 |

不要只靠 Checkpointer 作为业务账本，也不要把跨线程用户资料误当成某条 thread 的 checkpoint。通常一个服务同时使用图状态保存器与业务数据库，各自负责不同数据。

![](https://g.alicdn.com/aone-tb/thoughts-front/images/no-search-result.c0ec38f7.png)

你可以将零散的思绪与文字先整理为草稿

添加子内容

删除等操作

添加子内容
# ：更多大模型学习资源+V备用fee1024
