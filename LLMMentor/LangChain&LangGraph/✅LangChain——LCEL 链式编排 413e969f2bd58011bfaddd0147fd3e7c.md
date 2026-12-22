# ✅LangChain——LCEL 链式编排

---

## title: ✅LangChain——LCEL 链式编排 · 云效 Thoughts · 企业级知识库
url: [https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6ae8641374e403000149bab0](https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6ae8641374e403000149bab0)
publishedTime:

## ✅LangChain——LCEL 链式编排

LCEL 是 LangChain Expression Language（LangChain 表达式语言）的简称。它建立在统一的 `Runnable` 接口之上，让 Prompt、Chat Model、Retriever、Output Parser 和普通 Python 函数可以像积木一样组合。

LCEL 最常见的写法是 `a | b | c` ：把前一个组件的输出传给后一个组件。组合后得到的对象仍是 Runnable，可以调用 `.invoke()` 、`.ainvoke()` 、`.batch()` 、`.abatch()` 、`.stream()` 等方法。

### Runnable 是什么

`Runnable` 可以先理解为 LangChain 定义的一种 **可执行步骤接口** 。model、Prompt、Retriever、输出解析器，以及经过包装的 Python 函数，都能以统一方式接收输入并返回结果。它不是大模型本身，也不是某条特定的链；它是 LCEL 能把不同组件接起来的共同“插头”。

> 如果你熟悉 Java，最接近的类比是 `Function<Input, Output>`
> 

一个 Runnable 最基本的工作方式是：

```
输入 → 执行一个步骤 → 输出

Plain Text
```

例如，下面将普通 Python 函数包装为 Runnable：

```
from langchain_core.runnables import RunnableLambda

def normalize(text: str) -> str:
    return text.strip().lower()

normalizer = RunnableLambda(normalize)
result = normalizer.invoke("  LangChain  ")
print(result)  # langchain

Python
```

对象暴露 `.invoke()` ，代表可以按 LangChain 的标准方式运行；常用调用方法包括：

|  |  |
| --- | --- |
| 方法 | 用途 |
| `invoke(input)` | 同步执行一条输入 |
| `ainvoke(input)` | 异步执行一条输入 |
| `batch(inputs)` / `abatch(inputs)` | 批量运行多条输入 |
| `stream(input)` / `astream(input)` | 流式读取输出块 |

并不是每个步骤都会以同样高效的方式实现这些能力。例如，Runnable 的默认批处理可能是并发调用多次 `invoke()` ；Runnable 序列的流式能力也取决于组成步骤能否逐块处理数据。

### 最小链：Prompt → Model → Parser

先装 LangChain 和所需模型集成包：

```
pip install -U langchain langchain-openai

Bash
```

然后把三个步骤串起来：

```
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_openai import ChatOpenAI

model = ChatOpenAI(model="gpt-4.1-mini", temperature=0)

prompt = ChatPromptTemplate.from_messages([
    ("system", "你是中文技术写作助手。"),
    ("human", "请用三句话介绍：{topic}"),
])

chain = prompt | model | StrOutputParser()
answer = chain.invoke({"topic": "LangChain Expression Language"})
print(answer)

Python
```

每个步骤的输入输出依次是：

```
dict(topic=...) → PromptValue / 消息 → AIMessage → str

Plain Text
```

- `ChatPromptTemplate` 将带变量的模板渲染成模型消息。
- `ChatOpenAI` 接收消息并返回 `AIMessage` 。
- `StrOutputParser` 把消息内容提取成普通字符串。

链的好处不只是少写几行代码。每个步骤仍然可以单独查看、替换和调试；整个链还有统一的执行接口。

### 统一执行接口

LCEL 组合出来的 Runnable 通常可以用同一套方法运行：

```
# 一条输入
result = chain.invoke({"topic": "LCEL"})

# 异步调用
result = await chain.ainvoke({"topic": "LCEL"})

# 多条独立输入
results = chain.batch([
    {"topic": "RunnableSequence"},
    {"topic": "RunnableParallel"},
])

# 流式输出；注意每个步骤都需要支持或允许流式传播
for chunk in chain.stream({"topic": "LCEL"}):
    print(chunk, end="", flush=True)

Python
```

Runnable 组合会沿各组件传播异步、批量、流式等调用方式，但不是所有链都能端到端流式：如果中间一步必须先收齐全部输入（例如某个整体解析或聚合步骤），输出就要等那一步完成。批量默认实现常通过并行调用完成，生产环境应设置并发上限、限流和超时，特别是调用模型 API 时

### 配置、重试与调试

可以通过 `config` 将 tags 和 metadata 等运行参数传入整个链，便于日志和追踪：

```
result = chain.invoke(
    {"topic": "LCEL"},
    config={
        "tags": ["tutorial", "summary"],
        "metadata": {"request_id": "req-123"},
    },
)

Python
```

Runnable 还提供 `.with_retry()` 、`.with_fallbacks()` 等组合能力。例如：

```
resilient_model = model.with_retry(stop_after_attempt=3)
chain = prompt | resilient_model | StrOutputParser()

Python
```

重试要针对可恢复的错误；涉及付款、写数据库或提交外部系统时，还要保证幂等，避免一次失败后重复执行副作用。

![](https://g.alicdn.com/aone-tb/thoughts-front/images/no-search-result.c0ec38f7.png)

你可以将零散的思绪与文字先整理为草稿

添加子内容

删除等操作

添加子内容
# ：更多大模型学习资源+V备用fee1024
