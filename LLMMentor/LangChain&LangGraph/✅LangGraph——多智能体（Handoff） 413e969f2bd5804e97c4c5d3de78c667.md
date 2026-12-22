# ✅LangGraph——多智能体（Handoff）

---

## title: ✅LangGraph——多智能体（Handoff） · 云效 Thoughts · 企业级知识库
url: [https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6aeb18e474e40300014c2991](https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6aeb18e474e40300014c2991)
publishedTime:

## ✅LangGraph——多智能体（Handoff）

LangGraph 里做多智能体，核心就是把每个 Agent 当成图节点，用共享 State 传递上下文，再用边控制路由。

#### ✅LangChain——多智能体

为什么要用多智能体，什么是多智能体，我们前面讲过了，就不重复讲了。 目前基于LangChain可以实现以下几种多Agent模式： Sub Agent

LLMentor

前面介绍了多智能体的几种模式，并讲了langchain的subagent实现方式，这里再介绍下langgraph中handoff的方案。

其实，我们用了LangGraph之后，node之间的自然流转也是一种handoff，但是这和我们要讲的Agent之间的handoff还是有点区别。

|  |  |  |
| --- | --- | --- |
|  | 普通节点流转 | Handoff |
| 谁决定去哪 | 你写的路由函数，按 state 判断，结果是确定的 | LLM 在推理时自己决定调用 `transfer_to_xxx` |
| 在哪一层做决定 | 父图里，节点执行完之后 | 子 agent 内部，工具执行时 |

其实也就是说，靠Graph的node的普通流转是你提前把规则写死。Handoff 是让 agent 自己判断"这个问题不归我，转给别人"。决定权在 LLM 手里，就只能通过工具调用来表达，复杂度也就是从这里来的。

LangGraph 里做 handoff 主要就做这几件事：

**1、** **把每个 Agent 当成父图里的一个节点**

用 `create_agent` 创建子 Agent，然后直接挂到图上：

```
builder.add_node("order_agent", order_agent)
builder.add_node("refund_agent", refund_agent)
Plain Text
```

这里 `order_agent` / `refund_agent` 本质是子图，父图把它们当作普通节点。

**2、** **给每个 Agent 配备“移交工具”**

移交不是靠 LLM 口头说“转给退款专家”，而是靠一个真实工具，比如：

```
@tool
def transfer_to_refund(runtime: ToolRuntime) -> Command:
    ...
    return Command(
        goto="refund_agent",
        update={...},
        graph=Command.PARENT,
    )

Plain Text
```

这个工具会被放进当前 Agent 的 `tools` 里，比如订单 Agent 持有 `transfer_to_refund` ，退款 Agent 持有 `transfer_to_order`

**3、移交** **工具里返回** `**Command**` **，做goto**

handoff 的核心就是 `Command` ：

- `goto="refund_agent"` ：指定下一个要执行的节点；
- `update={...}` ：更新父图状态，比如 `active_agent` 、 `messages` ；
- `graph=Command.PARENT` ：说明这个跳转发生在父图，而不是当前子图内部。

也就是说，handoff 不是“先更新状态，再由 router 读状态跳转”，而是工具直接告诉父图：下一步去哪、带什么数据。

**4、** **补一条配对的** `**ToolMessage**`

LLM 发起工具调用后，需要一条工具响应来闭合对话轮次。所以 handoff 工具里要构造：

```
ToolMessage(
    content="Transferred to refund agent from order agent",
    tool_call_id=runtime.tool_call_id,
)

Plain Text
```

否则对话历史里会出现“有 tool call 但没有 tool response”的不完整结构

**完整代码示例如下：**

```
from typing import Literal

from langchain.agents import AgentState, create_agent
from langchain.messages import AIMessage, ToolMessage
from langchain.tools import tool, ToolRuntime
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, START, END
from langgraph.types import Command
from typing_extensions import NotRequired
import os

llm = ChatOpenAI(
    model="qwen3.8-flash",
    api_key="sk-xxx",
    base_url="<https://dashscope.aliyuncs.com/compatible-mode/v1>",
    temperature=0,
)

# ============================================================
# 2. 定义 State (继承 AgentState，添加 active_agent 追踪)
# ============================================================
class MultiAgentState(AgentState):
    """多智能体状态：追踪当前活跃的 Agent"""
    active_agent: NotRequired[str]

# ============================================================
# 3. 创建 Handoff Tools (核心机制)
# ============================================================
@tool
def transfer_to_refund(runtime: ToolRuntime) -> Command:
    """移交到退款专家。当用户明确咨询退款、退款进度或退款规则时调用此工具。"""
    # 获取触发移交的 AI 消息（包含 tool call 的那条）
    last_ai_message = next(
        msg for msg in reversed(runtime.state["messages"])
        if isinstance(msg, AIMessage)
    )
    # 创建虚拟 ToolMessage 完成 tool call-response 配对
    transfer_message = ToolMessage(
        content="Transferred to refund agent from order agent",
        tool_call_id=runtime.tool_call_id,
    )
    return Command(
        goto="refund_agent",
        update={
            "active_agent": "refund_agent",
            # 只传递 handoff pair，不做上下文膨胀
            "messages": [last_ai_message, transfer_message],
        },
        graph=Command.PARENT,
    )

@tool
def transfer_to_order(runtime: ToolRuntime) -> Command:
    """移交到订单专家。当用户问题不再是退款，而是订单状态、物流、发货时调用此工具。"""
    last_ai_message = next(
        msg for msg in reversed(runtime.state["messages"])
        if isinstance(msg, AIMessage)
    )
    transfer_message = ToolMessage(
        content="Transferred to order agent from refund agent",
        tool_call_id=runtime.tool_call_id,
    )
    return Command(
        goto="order_agent",
        update={
            "active_agent": "order_agent",
            "messages": [last_ai_message, transfer_message],
        },
        graph=Command.PARENT,
    )

# ============================================================
# 4. 创建 Agent (每个 Agent 自带 system prompt + tools)
# ============================================================
order_agent = create_agent(
    model=llm,
    tools=[transfer_to_refund],
    system_prompt=(
        "你是订单专家，负责回答订单状态查询、物流跟踪、发货进度等问题。"
        "如果用户明确咨询退款、退款进度或退款规则，"
        "请调用 transfer_to_refund 工具将对话移交给退款专家。"
        "否则直接回答用户问题。"
    ),
)

refund_agent = create_agent(
    model=llm,
    tools=[transfer_to_order],
    system_prompt=(
        "你是退款专家，负责处理退款申请、退款进度查询、退款规则说明等问题。"
        "如果用户问题不再是退款相关，而是订单状态、物流或发货进度，"
        "请调用 transfer_to_order 工具将对话移交给订单专家。"
    ),
)

# ============================================================
# 5. 创建 Agent Node (图节点包装器)
# ============================================================
def call_order_agent(state: MultiAgentState) -> Command:
    """调用订单专家的节点"""
    response = order_agent.invoke(state)
    return response

def call_refund_agent(state: MultiAgentState) -> Command:
    """调用退款专家的节点"""
    response = refund_agent.invoke(state)
    return response

# ============================================================
# 6. 创建路由函数
# ============================================================
def route_after_agent(
    state: MultiAgentState,
) -> Literal["order_agent", "refund_agent", "__end__"]:
    """
    每个 Agent 执行完毕后，检查是否需要移交或结束。
    - 如果最后一条消息是 AIMessage 且没有 tool calls，说明 Agent 已直接回复用户 -> 结束
    - 否则根据 active_agent 路由到对应节点
    """
    messages = state.get("messages", [])

    if messages:
        last_msg = messages[-1]
        # Agent 直接回复（无 tool call） -> 结束对话
        if isinstance(last_msg, AIMessage) and not last_msg.tool_calls:
            return "__end__"

    # 否则路由到当前活跃的 Agent
    active = state.get("active_agent", "order_agent")
    return active if active else "order_agent"

def route_initial(state: MultiAgentState) -> Literal["order_agent", "refund_agent"]:
    """初始路由：默认从订单专家开始"""
    return state.get("active_agent") or "order_agent"

# ============================================================
# 7. 构建 Graph
# ============================================================
builder = StateGraph(MultiAgentState)

# 添加节点
builder.add_node("order_agent", call_order_agent)
builder.add_node("refund_agent", call_refund_agent)

# 初始路由
builder.add_conditional_edges(
    START, route_initial, ["order_agent", "refund_agent"]
)

# 每个 Agent 执行后的条件路由
builder.add_conditional_edges(
    "order_agent", route_after_agent, ["order_agent", "refund_agent", END]
)
builder.add_conditional_edges(
    "refund_agent", route_after_agent, ["order_agent", "refund_agent", END]
)

# 编译
graph = builder.compile()

result2 = graph.invoke(
    {
        "messages": [
            {"role": "user", "content": "我的订单能退款吗？怎么退？"}
        ]
    }
)
for msg in result2["messages"]:
    if hasattr(msg, "pretty_print"):
        msg.pretty_print()
    else:
        print(f"  {msg.type}: {msg.content}")

Python
```

运行结果：

```
================================ Human Message =================================

我的订单能退款吗？怎么退？
================================== Ai Message ==================================
Tool Calls:
  transfer_to_refund (call_a6876fc6794c4e128a32afa7)
 Call ID: call_a6876fc6794c4e128a32afa7
  Args:
================================= Tool Message =================================
Name: transfer_to_refund

Transferred to refund agent from order agent
================================== Ai Message ==================================

您好！我是退款专家，很高兴为您服务 😊

关于退款，一般情况下**订单是可以申请退款的**，但具体能否退、怎么退，取决于以下几个因素：

### 一、能否退款的关键条件
1. **订单状态**：未发货、已发货未签收、已签收，退款规则不同。
2. **商品类型**：定制类、虚拟商品、生鲜等特殊商品可能不支持无理由退款。
3. **申请时间**：签收后通常在 **7 天无理由** 或 **15 天质量问题** 期限内可申请。
4. **商品状态**：是否影响二次销售（如已拆封、使用、损坏等）。

### 二、退款申请流程
1. 进入「我的订单」，找到需要退款的订单；
2. 点击「申请退款 / 退货退款」；
3. 选择退款原因（如：不想要了、商品质量问题、发错货等）；
4. 上传凭证（质量问题建议拍照/录像）；
5. 提交后等待商家审核；
6. 审核通过后，按提示寄回商品（如需退货）；
7. 商家收货确认后，退款将原路返回您的支付账户。

### 三、退款到账时间
- **余额/微信/支付宝**：一般 1–3 个工作日；
- **银行卡**：可能需 3–7 个工作日，具体以银行处理为准。

---

为了更准确地帮您判断，麻烦您告诉我：
1. 您的**订单号**是多少？
2. 目前订单处于什么状态（未发货 / 已发货 / 已签收）？
3. 您想退款的原因是什么？

我会为您查询具体情况并协助办理～
Plain Text
```

![](https://g.alicdn.com/aone-tb/thoughts-front/images/no-search-result.c0ec38f7.png)

你可以将零散的思绪与文字先整理为草稿

添加子内容

删除等操作

添加子内容
# ：更多大模型学习资源+V备用fee1024
