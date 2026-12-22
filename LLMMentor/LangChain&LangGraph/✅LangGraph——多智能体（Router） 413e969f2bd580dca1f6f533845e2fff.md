# ✅LangGraph——多智能体（Router）

---

## title: ✅LangGraph——多智能体（Router） · 云效 Thoughts · 企业级知识库
url: [https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6aeb25703fb9180001319ef8](https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6aeb25703fb9180001319ef8)
publishedTime:

## ✅LangGraph——多智能体（Router）

LangGraph 里做多智能体，核心就是把每个 Agent 当成图节点，用共享 State 传递上下文，再用边控制路由。

#### ✅LangChain——多智能体

为什么要用多智能体，什么是多智能体，我们前面讲过了，就不重复讲了。 目前基于LangChain可以实现以下几种多Agent模式： Sub Agent

LLMentor

前面介绍了多智能体的几种模式，并讲了langchain的subagent实现方式，这里再介绍下langgraph中router的方案。

```
import os
from typing import Literal, Annotated
from typing_extensions import TypedDict

from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.checkpoint.memory import InMemorySaver

# ── 配置 ──────────────────────────────────────────────────────────────

llm = ChatOpenAI(
    model="qwen3.8-flash",
    api_key="sk-078848c8764344caa581bdca22497c52",
    base_url="<https://dashscope.aliyuncs.com/compatible-mode/v1>",
    temperature=0,
)

class RouterState(TypedDict):
    messages: Annotated[list, add_messages]
    route: str  # router 的分类结果

def router_node(state: RouterState) -> RouterState:
    """Router：对查询做意图分类，返回分类标签。"""
    system = (
        "你是一个查询路由器。将用户查询分类为以下之一：\n"
        "- order：关于订单状态、物流、发货进度的问题\n"
        "- refund：关于退款、退款进度、退款规则的问题\n"
        "只返回一个单词：order 或 refund，不要输出其他内容。"
    )
    messages = [SystemMessage(content=system)] + state["messages"]
    result = llm.invoke(messages)
    route = result.content.strip().lower()
    # 兜底：如果 LLM 没按预期返回，默认走 order
    if route not in ("order", "refund"):
        route = "order"
    return {"route": route}

def order_agent_node(state: RouterState) -> RouterState:
    """订单专家节点。"""
    system = "你是订单专家，负责回答订单状态、物流、发货进度等问题。"
    messages = [SystemMessage(content=system)] + state["messages"]
    ai_msg = llm.invoke(messages)
    return {"messages": [AIMessage(content=f"[OrderAgent] {ai_msg.content}")]}

def refund_agent_node(state: RouterState) -> RouterState:
    """退款专家节点。"""
    system = "你是退款专家，负责处理退款申请、退款进度、退款规则等问题。"
    messages = [SystemMessage(content=system)] + state["messages"]
    ai_msg = llm.invoke(messages)
    return {"messages": [AIMessage(content=f"[RefundAgent] {ai_msg.content}")]}

def route_after_router(state: RouterState) -> Literal["order_agent", "refund_agent"]:
    """根据 router 的分类结果路由到对应 Agent。"""
    return {"order": "order_agent", "refund": "refund_agent"}[state["route"]]

def build_router():
    workflow = StateGraph(RouterState)
    workflow.add_node("router", router_node)
    workflow.add_node("order_agent", order_agent_node)
    workflow.add_node("refund_agent", refund_agent_node)

    workflow.add_edge(START, "router")
    workflow.add_conditional_edges("router", route_after_router)
    workflow.add_edge("order_agent", END)
    workflow.add_edge("refund_agent", END)

    return workflow.compile()

app_a = build_router()
result_a = app_a.invoke(
    {"messages": [HumanMessage(content="我的订单能退吗？")]}
)
for msg in result_a["messages"]:
    if isinstance(msg, (HumanMessage, AIMessage)):
        print(f"  {msg.content}")

Python
```

以上代码，可以根据用户的问题，路由给不同的agent进行回答。

以上示例就是构建了一张 **“分类 → 分发 → 专家回答”的有向图** ，核心不是让 Agent 自己决定交给谁，而是由一个独立的 **Router 节点** 先把用户问题分类，再通过 **条件边** 把请求路由到对应的专家 Agent

Router 节点负责意图分类，然后通过设置变量route的值，决定下一个agent谁来执行。两个Agent节点不需要知道路由逻辑，也不判断要不要移交，只按自己的系统提示词回答。

### 和 Handoff 的区别

|  |  |  |
| --- | --- | --- |
| **维度** | **Router** | **Handoff** |
| 决策者 | 独立 Router 节点 | 子 Agent 通过 Handoff Tool 自主移交 |
| 路由方式 | `add_conditional_edges` | `Command` + `goto` |
| 适用场景 | 单轮、单领域分类 | 多轮对话中动态切换角色 |

![](https://g.alicdn.com/aone-tb/thoughts-front/images/no-search-result.c0ec38f7.png)

你可以将零散的思绪与文字先整理为草稿

添加子内容

删除等操作

添加子内容
# ：更多大模型学习资源+V备用fee1024
