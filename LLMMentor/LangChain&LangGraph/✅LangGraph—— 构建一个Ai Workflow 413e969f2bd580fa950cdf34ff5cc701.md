# ✅LangGraph—— 构建一个Ai Workflow

---

## title: ✅LangGraph—— 构建一个Ai Workflow · 云效 Thoughts · 企业级知识库
url: [https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/69882c2e51b1440001341e35](https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/69882c2e51b1440001341e35)
publishedTime:

## ✅LangGraph—— 构建一个Ai Workflow

### LangGraph使用

前面介绍过ai workflow了，我们尝试着用python的langgraph框架实现一个ai workflow，关于langgraph 的重要组件和用法，前面介绍过了，这里不再赘述。

实现一个这样的工作流：根据用户输出的内容，识别他的意图做数据检索，然后用自然语言返回给用户

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1767529169175-9a9523bf-4953-4276-a190-f51b0061aa12.png)

使用langgraph来实现，初始化环境：

```
uv init langgraph_test
cd langgraph_test
uv venv
source .venv/bin/activate
Plain Text
```

编写main.py中的代码：

```
import os
from typing import TypedDict
from langgraph.graph import StateGraph, END
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate

# 注意：StateGraph 拼写修正（原代码拼错为 StateGragh）
from langgraph.graph import StateGraph  # 正确导入

OPENAI_API_KEY = "<你的 api key>"
OPENAI_API_BASE = "<https://dashscope.aliyuncs.com/compatible-mode/v1>"

# ---- Step 1: 定义状态（State） ----
class WorkflowState(TypedDict):
    user_input: str
    processed_input: str
    intent: str
    retrieved_data: str
    final_response: str

# ---- Step 2: 初始化 LLM ----
llm = ChatOpenAI(
    model="deepseek-v3",
    api_key=OPENAI_API_KEY,
    base_url=OPENAI_API_BASE,
    temperature=0.1,
)

# ---- Step 3: 定义各个节点函数（增加 print 输出）----

def preprocess_input(state: WorkflowState) -> dict:
    raw = state["user_input"]
    processed = raw.strip().lower()
    print(f"🔍 [preprocess] 输入: '{raw}' → 输出: '{processed}'")
    return {"processed_input": processed}

def detect_intent(state: WorkflowState) -> dict:
    from langchain_core.messages import HumanMessage
    prompt = ChatPromptTemplate.from_messages([
        ("system", "你是一个意图分类器。请根据用户输入判断其意图，只输出一个词：'weather'、'news' 或 'other'。"),
        ("human", "{input}")
    ])
    chain = prompt | llm
    response = chain.invoke({"input": state["processed_input"]})
    intent = response.content.strip().lower()
    if intent not in ["weather", "news"]:
        intent = "other"
    print(f"🧠 [detect_intent] 输入: '{state['processed_input']}' → 意图: '{intent}'")
    return {"intent": intent}

def retrieve_data(state: WorkflowState) -> dict:
    intent = state["intent"]
    if intent == "weather":
        data = "今天北京晴，气温5°C。"
    elif intent == "news":
        data = "今日头条：AI技术取得新突破。"
    else:
        data = "无法提供相关信息。"
    print(f"📦 [retrieve] 意图: '{intent}' → 检索数据: '{data}'")
    return {"retrieved_data": data}

def generate_response(state: WorkflowState) -> dict:
    prompt = ChatPromptTemplate.from_messages([
        ("system", "你是一个有帮助的助手，请根据提供的信息生成简洁友好的回答。"),
        ("human", "用户问题：{question}\n相关信息：{info}")
    ])
    chain = prompt | llm
    response = chain.invoke({
        "question": state["user_input"],
        "info": state["retrieved_data"]
    })
    print(f"💬 [respond] 生成最终回复: '{response.content}'")
    return {"final_response": response.content}

# ---- Step 4: 构建图 ----
workflow = StateGraph(WorkflowState)

workflow.add_node("preprocess", preprocess_input)
workflow.add_node("detect_intent", detect_intent)
workflow.add_node("retrieve", retrieve_data)
workflow.add_node("respond", generate_response)

workflow.set_entry_point("preprocess")
workflow.add_edge("preprocess", "detect_intent")
workflow.add_edge("detect_intent", "retrieve")
workflow.add_edge("retrieve", "respond")
workflow.add_edge("respond", END)

app = workflow.compile()

# ---- Step 5: 运行并观察流程 ----
if __name__ == "__main__":
    inputs = {"user_input": "今天天气怎么样？"}

    print("🚀 开始执行工作流...\n")

    # 方法1：使用 stream() 查看每一步的输出（推荐！）
    for step in app.stream(inputs):
        print("\n📌 当前步骤状态更新:")
        for k, v in step.items():
            print(f"  {k}: {v}")
        print("-" * 50)

    # 如果你只想看最终结果（可选）
    # result = app.invoke(inputs)
    # print("\n✅ 最终结果:", result["final_response"])

Python
```

添加依赖： `uv add langgraph langchain-openai`

运行代码： `uv run main.py`

最终输出结果如下：

```
🚀 开始执行工作流...

🔍 [preprocess] 输入: '今天天气怎么样？' → 输出: '今天天气怎么样？'

📌 当前步骤状态更新:
  preprocess: {'processed_input': '今天天气怎么样？'}
--------------------------------------------------
🧠 [detect_intent] 输入: '今天天气怎么样？' → 意图: 'weather'

📌 当前步骤状态更新:
  detect_intent: {'intent': 'weather'}
--------------------------------------------------
📦 [retrieve] 意图: 'weather' → 检索数据: '今天北京晴，气温5°C。'

📌 当前步骤状态更新:
  retrieve: {'retrieved_data': '今天北京晴，气温5°C。'}
--------------------------------------------------
💬 [respond] 生成最终回复: '今天北京天气晴朗，气温5°C，适合外出但要注意保暖哦~'

📌 当前步骤状态更新:
  respond: {'final_response': '今天北京天气晴朗，气温5°C，适合外出但要注意保暖哦~'}
Plain Text
```

以上实现就是一个 AI Workflow，它把任务拆成多个步骤，由程序规定执行顺序，其中“意图识别”和“回答生成”使用大模型，“输入预处理”和“获取数据”使用普通 Python 逻辑。AI 工作流并不要求每一步都由 AI 完成。

这个工作流比较简单，实现了我们的要求，那么他还有没有优化空间呢？肯定是有的，以下这几个是我们可以考虑的，涉及到的内容本章节也都会讲到：

**1、可视化的流程编排页面**

**2、丰富的流程节点类型**

**3、集成众多第三方工具和平台**

**4、更加智能的工作流**

![](https://g.alicdn.com/aone-tb/thoughts-front/images/no-search-result.c0ec38f7.png)

你可以将零散的思绪与文字先整理为草稿

添加子内容

删除等操作

添加子内容
# ：更多大模型学习资源+V备用fee1024
