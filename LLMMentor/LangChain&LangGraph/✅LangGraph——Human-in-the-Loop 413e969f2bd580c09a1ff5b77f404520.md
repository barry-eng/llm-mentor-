# ✅LangGraph——Human-in-the-Loop

---

## title: 云效 Thoughts · 企业级知识库
url: [https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6ae863833fb91800012f6c38](https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6ae863833fb91800012f6c38)
publishedTime:

## ✅LangGraph——Human-in-the-Loop

#### ✅Agent常用架构：Human in the Loop

Human-in-the-Loop（简称 HITL） 指的是在 AI 系统中的自动决策或执行过程中，引入人类用户作为“必要参与者”，在关键节点对 AI 的行为和结果进行审查、确认或修正，而不是让模型完全自动完成端到端的执行。 在 Agent

LLMentor

Human-in-the-Loop（HITL，人机协同）是让工作流在需要人判断的地方暂停，等待外部答复后再继续。典型场景包括审批、内容审核、数据纠错、低置信度结果确认和有副作用操作的授权

#### ✅LangGraph——Checkpointer

LangGraph 的 Checkpointer（检查点保存器）负责在图运行过程中，按步骤持久化 Graph State 的快照。之后应用可以读取当前状态、恢复被中断的流程、从失败处继续，或查看过去运行到哪些节点。 可以把它先看成图执行过程

LLMentor

### LangGraph 的核心机制

**`interrupt()`** **：暂停并提出请求**

在节点中调用 `interrupt(payload)` 会暂停图执行。 `payload` 是可以序列化的 JSON，通常包含待审核对象、相关上下文和期望操作。该值会返回给调用方；默认 `invoke()` API 将中断信息放在结果的 `__interrupt__` 字段中。

**Checkpointer：保存可恢复状态**

图必须配置 checkpointer，才能在中断时保存状态。开发时可用内存型 saver；生产环境应选择持久化后端，例如 PostgreSQL。内存型 saver 在进程重启后会丢失检查点，因此不能替代生产持久化存储。

**`thread_id`** **：定位要恢复的执行**

调用和恢复时都要传入相同的 `thread_id` 。它让 checkpointer 找到对应线程的状态；换成新的 ID 就会开始一条新的执行，而不是恢复原来的中断。

**`Command(resume=...)`** **：把人工回复交回节点**

恢复图时，传入 `Command(resume=human_response)` 。 `human_response` 会成为节点中 `interrupt()` 的返回值，节点据此更新状态或决定后续路由。恢复调用应使用原来的 `thread_id` 。

### 示例：执行前审批

下面的图在危险操作前暂停，人工批准后继续；拒绝则结束流程。示例使用 `InMemorySaver` 便于本地演示，生产环境应替换为持久化 checkpointer。

```
from typing import Literal
from typing_extensions import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

class State(TypedDict):
    action_details: str
    status: str

def approval_node(state: State) -> Command[Literal["execute", "cancel"]]:
    decision = interrupt({
        "question": "是否批准执行此操作？",
        "details": state["action_details"],
    })
    return Command(goto="execute" if decision["approved"] else "cancel")

def execute_node(state: State):
    # 在这里调用外部服务执行实际操作。
    return {"status": "approved_and_executed"}

def cancel_node(state: State):
    return {"status": "rejected"}

builder = StateGraph(State)
builder.add_node("approval", approval_node)
builder.add_node("execute", execute_node)
builder.add_node("cancel", cancel_node)
builder.add_edge(START, "approval")
builder.add_edge("execute", END)
builder.add_edge("cancel", END)

graph = builder.compile(checkpointer=InMemorySaver())
config = {"configurable": {"thread_id": "approval-123"}}

# 首次运行：图在 approval 节点暂停，结果中包含 __interrupt__。
paused = graph.invoke(
    {"action_details": "向供应商支付 500 元", "status": "pending"},
    config=config,
)
print(paused["__interrupt__"])

# 收到人工决定后，用同一个 thread_id 恢复。
completed = graph.invoke(
    Command(resume={"approved": True}),
    config=config,
)
print(completed["status"])

Python
```

在实际应用中，服务端会把中断 payload 呈现为审核页面或任务队列中的待办项。审核者提交决定后，应用再调用恢复逻辑，并把最终状态反馈给界面或下游系统。

## 常见用法

以下代码展示节点或工具中的关键逻辑。运行时需将节点接入 `StateGraph` ，并像前文示例一样配置 checkpointer 和 `thread_id` ；代码中的外部服务函数需替换为项目自己的实现。

### 审批或拒绝

`interrupt()` 返回人工决定，节点用 `Command(goto=...)` 路由到执行或取消分支。建议将审批状态和后续动作分开：审核节点只负责收集决定，执行节点只在获批后调用外部系统。

```
from typing import Literal

from langgraph.types import Command, interrupt

def approval_node(state) -> Command[Literal["execute", "cancel"]]:
    decision = interrupt({
        "question": "是否执行这笔转账？",
        "amount": state["amount"],
        "recipient": state["recipient"],
    })

    if decision["approved"]:
        return Command(goto="execute")
    return Command(goto="cancel")

# 调用方收到中断后，将审核结果传回同一个 thread_id：
# graph.invoke(Command(resume={"approved": True}), config=config)

Python
```

### 审核并编辑模型输出

把待审核内容放入中断 payload，恢复时传回修订后的内容，再写回图状态。例如，审核模型生成的回复后，可将人工修改后的文本保存到 `state["draft"]` ，再交给发送节点。审核界面应明确区分“批准原文”和“提交修改后批准”。

```
from langgraph.types import interrupt

def review_draft(state):
    reviewed_text = interrupt({
        "instruction": "请审核并编辑回复；确认后提交最终文本。",
        "draft": state["draft"],
    })
    return {"draft": reviewed_text}

# 审核者修改后，调用方恢复图：
# graph.invoke(
#     Command(resume="您好，我们已为您安排退款。"),
#     config=config,
# )

Python
```

### 收集缺失信息

当必填信息缺失时，节点可以 `interrupt()` 并请求用户补充。恢复后，将输入写入状态，再继续查找、计算或生成。对于需要结构化回答的场景，可为 `interrupt()` 声明 `response_schema` ，让调用方获得预期输入的 JSON Schema；该能力要求 `langgraph>=1.2.12` ，使用前应确认项目版本。

```
from langgraph.types import Command, interrupt

def lookup_order(state):
    order_id = state.get("order_id")
    if not order_id:
        order_id = interrupt({
            "question": "请提供订单号，以便查询订单状态。",
        })

    order = fetch_order(order_id)  # 示例函数：调用订单服务
    return {"order_id": order_id, "order": order}

# 用户补充订单号后：
# graph.invoke(Command(resume="ORD-2026-1042"), config=config)
Python
```

![](https://g.alicdn.com/aone-tb/thoughts-front/images/no-search-result.c0ec38f7.png)

你可以将零散的思绪与文字先整理为草稿

添加子内容

删除等操作

添加子内容
# ：更多大模型学习资源+V备用fee1024
