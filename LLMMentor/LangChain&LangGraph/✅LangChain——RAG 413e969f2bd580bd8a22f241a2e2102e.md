# ✅LangChain——RAG

---

## title: 云效 Thoughts · 企业级知识库
url: [https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6ad9ef2da7c8ff00016baea4](https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6ad9ef2da7c8ff00016baea4)
publishedTime:

## ✅LangChain——RAG

### RAG

RAG是一种在推理时把外部资料检索出来并提供给模型的应用模式。它适用于模型训练知识之外、经常变化或规模大到不能全塞进提示词的内容，例如内部手册、产品文档、规章制度。

前面我们也介绍过RAG了，基本上是要分成两个阶段：

```
离线/更新阶段：原始文件 → 解析成 Document → 按语义切块 → Embedding → 向量库

在线问答阶段：用户问题 → 问题 Embedding → 检索相关片段 → 拼入提示词 → 模型生成答案
Objective-C
```

下面是一个示例：

```
from langchain_core.documents import Document
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_openai import OpenAIEmbeddings
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

model = ChatOpenAI(
    model="qwen3.8-flash",
    api_key="sk-xxx",
    base_url="<https://dashscope.aliyuncs.com/compatible-mode/v1>",
    temperature=0,
)

embeddings = OpenAIEmbeddings(model="text-embedding-v4",
            api_key="sk-xxxx",
            base_url="<https://dashscope.aliyuncs.com/compatible-mode/v1>",
            check_embedding_ctx_length=False)
store = InMemoryVectorStore(embedding=embeddings)

docs = [
    Document(
        page_content="成都住宿标准：员工住宿费上限为每晚 800 元。",
        metadata={"source": "travel-policy.md", "section": "住宿", "city": "成都"},
    ),
    Document(
        page_content="出差报销应在行程结束后 30 天内提交。",
        metadata={"source": "travel-policy.md", "section": "报销期限"},
    ),
]
store.add_documents(docs)

question = "我在成都出差，住宿费每晚最多能报多少？"
matches = store.similarity_search(question, k=3)
context = "\n\n".join(
    f"来源：{doc.metadata.get('source')}；内容：{doc.page_content}"
    for doc in matches
)

qa_prompt = ChatPromptTemplate.from_messages([
    ("system", "只根据给定资料回答。资料没有答案时明确说不知道，并引用资料来源。"),
    ("human", "资料：\n{context}\n\n问题：{question}"),
])
answer = model.invoke(qa_prompt.invoke({"context": context, "question": question}))
print(answer.content)
Python
```

这个例子很简单，只是演示langchain中确实通过了rag的相关支持。

### 模块化RAG

前面我们给大家介绍过langchain4j框架，在介绍rag的时候也提到他支持模块化rag，langchain肯定也支持。

LangChain 的模块化 RAG，核心是把“读数据、切分、向量化、存储、检索、组装上下文、生成答案”拆成边界清楚的组件。常见构件有：

|  |  |  |
| --- | --- | --- |
| 模块 | 输入 → 输出 | 之后可以单独替换或改进的内容 |
| Loader | 文件/数据源 → `Document` 列表 | PDF、对象存储、数据库、云盘或内部知识系统 |
| Splitter | 大文档 → 带元数据的小片段 | 按字符、标题、Markdown 结构、语义边界或父子文档切分 |
| Embeddings | 文本 → 向量 | 不同供应商或本地嵌入模型；索引和查询必须保持向量空间兼容 |
| Vector store | 文档/向量 → 持久化索引 | 本地开发库、专用向量数据库，或已有搜索系统适配层 |
| Retriever | 问题 → 相关 `Document` | 向量相似度、关键词/BM25、元数据过滤、混合检索、重排 |
| Prompt / Generator | 问题 + 证据 → 答案 | 提示词、模型、结构化回答、引用/拒答规则 |

组件之间可以通过Runnable 接口连接。

下面给一个 **检索阶段模块化 RAG** 实现：把问题改写、混合检索、重排序拆成独立模块，最后用 LangChain 的 `Runnable` 串成一条检索链路：

需要额外安装依赖：

```
pip install langchain-community langchain-chroma rank_bm25 sentence-transformers
Plain Text
```

```
from typing import List, Dict
from langchain_core.documents import Document
from langchain_core.runnables import RunnableLambda, RunnableParallel
from langchain_core.prompts import ChatPromptTemplate, PromptTemplate
from langchain_classic.chains import create_retrieval_chain
from langchain_classic.chains.combine_documents import create_stuff_documents_chain
from langchain_openai import ChatOpenAI
from langchain_classic.retrievers.multi_query import MultiQueryRetriever
from langchain_classic.retrievers import EnsembleRetriever
from langchain_community.retrievers import BM25Retriever
from langchain_chroma import Chroma
from langchain_classic.retrievers.contextual_compression import ContextualCompressionRetriever
from langchain_classic.retrievers.document_compressors import CrossEncoderReranker
from langchain_community.cross_encoders import HuggingFaceCrossEncoder

# =====================
# 1. 问题改写模块
# =====================
def build_query_rewriter(llm, base_retriever):
    """
    使用 MultiQueryRetriever 把用户问题改写成多个检索变体，
    并行检索后合并结果，提升召回率。
    """
    return MultiQueryRetriever.from_llm(
        retriever=base_retriever,
        llm=llm,
    )

# =====================
# 2. 混合检索模块
# =====================
def build_hybrid_retriever(
    vector_store,
    documents: List[Document],
    vector_k: int = 10,
    bm25_k: int = 10,
    vector_weight: float = 0.7,
    bm25_weight: float = 0.3,
):
    """
    向量检索 + BM25 关键词检索，内部使用 RRF 融合。
    向量擅长语义匹配，BM25 擅长专有名词、编号、缩写匹配。
    """
    vector_retriever = vector_store.as_retriever(
        search_kwargs={"k": vector_k}
    )

    bm25_retriever = BM25Retriever.from_documents(documents)
    bm25_retriever.k = bm25_k

    return EnsembleRetriever(
        retrievers=[bm25_retriever, vector_retriever],
        weights=[bm25_weight, vector_weight],
    )

# =====================
# 3. 重排序模块
# =====================
# def build_reranker_retriever(
#     base_retriever,
#     rerank_model_name: str = "BAAI/bge-reranker-v2-m3",
#     top_n: int = 5,
# ):
#     """
#     先粗召回 10~20 条，再用 Cross-Encoder 重排序，
#     最终只保留最相关的 top_n 条。
#     """
#     rerank_model = HuggingFaceCrossEncoder(model_name=rerank_model_name)
#     compressor = CrossEncoderReranker(model=rerank_model, top_n=top_n)

#     return ContextualCompressionRetriever(
#         base_compressor=compressor,
#         base_retriever=base_retriever,
#     )

# =====================
# 4. 模块化 RAG 检索链路
# =====================
def build_modular_rag_retriever(
    llm,
    vector_store,
    documents: List[Document],
    rerank_top_n: int = 5,
):
    """
    链路：
    用户问题 -> 问题改写 -> 混合检索 -> 重排序(HuggingFace Cross-Encoder) -> 返回文档
    返回 BaseRetriever，可直接传给 create_retrieval_chain
    """
    # 第一层：混合检索
    hybrid_retriever = build_hybrid_retriever(
        vector_store=vector_store,
        documents=documents,
    )

    # 第二层：问题改写 + 检索
    query_rewriter = build_query_rewriter(
        llm=llm,
        base_retriever=hybrid_retriever,
    )

    # 第三层：重排序
    # final_retriever = build_reranker_retriever(
    #     base_retriever=query_rewriter,
    #     top_n=rerank_top_n,
    # )

    return query_rewriter

# =====================
# 5. 提示词拼接 + LLM 生成（LangChain 内置 create_retrieval_chain）
# =====================
RAG_PROMPT = ChatPromptTemplate.from_messages([
    (
        "system",
        "你是一个严谨的知识库问答助手。请仅根据下面提供的参考资料回答用户问题。"
        "如果参考资料中没有相关信息，"
        "请直接回答“根据现有资料无法回答该问题”，不要编造。\n\n"
        "参考资料：\n{context}",
    ),
    ("human", "{input}"),
])

# 每篇文档拼接进 {context} 时的格式
DOCUMENT_PROMPT = PromptTemplate.from_template("- {page_content}")

def build_rag_chain(rag_retriever, llm):
    """
    链路：
    用户问题 -> 检索(rag_retriever) -> stuff 拼接参考资料 -> 提示词 -> LLM -> 回答
    输入 {"input": 问题}，返回 {input, context(List[Document]), answer}
    """
    combine_docs_chain = create_stuff_documents_chain(
        llm,
        RAG_PROMPT,
        document_prompt=DOCUMENT_PROMPT,
    )
    return create_retrieval_chain(rag_retriever, combine_docs_chain)

# =====================
# 6. 使用示例
# =====================
if __name__ == "__main__":
    from langchain_openai import OpenAIEmbeddings
    from langchain_text_splitters import RecursiveCharacterTextSplitter

    # 示例文档，实际可替换成你的知识库
    raw_texts = [
        "程序员Hollis是一个程序员，他擅长写代码。",
        "BM25 适合处理专有名词、缩写和精确关键词匹配。",
        "程序员就是一群热爱代码的人",
        "《深入理解JAVA核心技术》是一本畅销的计算机书籍，他的作者是程序员Hollis",
        "Hollis的中文翻译是霍利斯",
    ]

    documents = [Document(page_content=t) for t in raw_texts]

    # 注意：BM25Retriever 需要原始文档（未切分的），这里简化处理
    splitter_docs = [Document(page_content=t) for t in raw_texts]

    splitter = RecursiveCharacterTextSplitter(chunk_size=300, chunk_overlap=50)
    split_docs = splitter.split_documents(splitter_docs)

    embeddings = OpenAIEmbeddings(model="text-embedding-v4",
            api_key="sk-xxx",
            base_url="<https://dashscope.aliyuncs.com/compatible-mode/v1>",
            check_embedding_ctx_length=False)

    vector_store = Chroma.from_documents(split_docs, embeddings)

    llm = ChatOpenAI(
        model="qwen3.8-flash",
        api_key="sk-xxx",
        base_url="<https://dashscope.aliyuncs.com/compatible-mode/v1>",
        temperature=0,
    )

    # ---- HuggingFace Cross-Encoder 重排序 ----
    rag_retriever = build_modular_rag_retriever(
        llm=llm,
        vector_store=vector_store,
        documents=split_docs,
        rerank_top_n=3,
    )

    rag_chain = build_rag_chain(rag_retriever, llm)

    result = rag_chain.invoke({"input": "Hollis是谁？"})
    print("问题：", result["input"])
    print("\n参考资料：")
    for i, doc in enumerate(result["context"], 1):
        print(f"[{i}] {doc.page_content}")
    print("\n回答：")
    print(result["answer"])

Python
```

以上代码的重排序被我注释掉了，如果不注释的话，他会先做查询重写、然后做检索、再做重排序，然后再做提示词组装、再做LLM问答。是一个标准的模块化RAG的组装流程。

整体流程如下：

```
用户问题
  └─> ① 问题改写（MultiQueryRetriever）：LLM 把问题改写成多个查询
        └─> ② 混合检索（EnsembleRetriever）：每个查询都跑一遍
              ├─ BM25 关键词检索（权重 0.3）
              └─ Chroma 向量检索（权重 0.7）
              └─ 用加权 RRF 融合排序
        └─> 合并所有查询的结果并去重
  └─> ③ 重排序（Cross-Encoder，目前已注释掉）
  └─> ④ stuff 拼接：把文档塞进 Prompt 的 {context}
  └─> ⑤ LLM 生成回答
Plain Text
```

**MultiQueryRetriever** 是 LangChain 中用于提升 RAG 召回率的检索器组件，核心机制是让 LLM 将单个用户问题改写为多个不同表述的查询变体，并行检索后合并去重返回。

它的完整流程是：

1. 用户输入一个问题；
2. LLM 把它改写成多个不同表述的查询；
3. 每个改写后的查询交给 **底层检索器** 去检索；
4. 检索器从向量库/知识库里返回相关文档；
5. MultiQueryRetriever 把这些文档合并、去重后返回

所以，他的参数中需要有一个 `retriever` 。

**EnsembleRetriever 是 LangChain 中的混合检索器，用于把多个检索器的结果合并成一份最终排序。** EnsembleRetriever 用加权 RRF（倒数排名融合）合并两路结果。

**ContextualCompressionRetriever 是 LangChain 的“检索后处理包装器”，负责在基础检索器召回文档后、送入 LLM 之前，对结果做二次过滤、精简或重排序。** 它本身不做检索，而是 **包装** 一个 `base_retriever` ，再挂一个 `compressor` （压缩器），让每次检索结果自动经过压缩器处理。

**`build_rag_chain`** **就是把"检索到的文档"喂给 LLM 生成最终答案的生成链，属于 RAG 的"回答生成"阶段。**

![](https://g.alicdn.com/aone-tb/thoughts-front/images/no-search-result.c0ec38f7.png)

你可以将零散的思绪与文字先整理为草稿

添加子内容

删除等操作

添加子内容
# ：更多大模型学习资源+V备用fee1024
