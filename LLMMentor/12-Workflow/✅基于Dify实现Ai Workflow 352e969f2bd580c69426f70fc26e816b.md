# ✅基于Dify实现Ai Workflow

---

## title: ✅基于Dify实现Ai Workflow · 云效 Thoughts · 企业级知识库
url: [https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/69882cb7d31fed00010e2406](https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/69882cb7d31fed00010e2406)
publishedTime: undefined

## ✅基于Dify实现Ai Workflow

Anthropic在 《Building Effective Agents》这篇文章中也提了一些关于workflow用来构建智能体系统的一些"范式"。我们借助这几种范式也顺带介绍下工作流的常见搭建方式。

### Prompt Chaining

提示链模式将任务分解为一系列步骤，每次 LLM 调用都处理前一次 LLM 的输出。你可以在任何中间步骤上添加校验（如示图中的“Gate”），以确保该过程仍运行在正轨上。

![](https://cdn.nlark.com/yuque/0/2025/png/5378072/1763641767031-68b7312b-6ffc-4e8c-8229-29fb49d60f2f.png)

如以下方式，我们通过一个LLM链，生成一份公众号文章，三个不同的节点，分别做大纲生成，文章生成以及内容润色。

![](https://cdn.nlark.com/yuque/0/2025/png/5378072/1763641766942-6f594163-2991-4793-bcb3-7065fd00ebfe.png)

DSL内容（可直接导入Dify）：

PromptChain

ing.yml(6.4 KB)

### Routing

路由模式根据输入类型路由到不同专用处理流程或模型。

![](https://cdn.nlark.com/yuque/0/2025/png/5378072/1763641767330-917a750c-6ebf-4bf3-ba50-b4d600300b8e.png)

在上面的流程中，我们引入一个问题分类器，做用户的意图识别，根据意图分别路由到不同的分支，生成公众号文章或者小红书文案。

![](https://cdn.nlark.com/yuque/0/2025/png/5378072/1763641766982-387ef015-195a-4f73-b254-d74575b85d97.png)

DSL内容（可直接导入Dify）：

Rout

ing.yml(9.8 KB)

### Parallelization

LLM有时可以同时处理一项任务，并以编程方式聚合它们的输出，这种工作流称为并行模式。其具备两个关键变体：

- 分段 Sectioning : 将任务分解为并行运行的独立子任务。
- 投票 Voting ：多次运行同一任务，以获取到多样化的输出。

![](https://cdn.nlark.com/yuque/0/2025/png/5378072/1763641766950-cc1f2225-e69e-48f8-933e-198157278e8e.png)

比如以下工作流，我们通过并行的方式同时生成文章的标题和内容，最终组合成一篇完整的文章。

![](https://cdn.nlark.com/yuque/0/2025/png/5378072/1763641767707-989bd99c-618a-4321-851c-aafc8b441051.png)

DSL内容（可直接导入Dify）：

Parallelizat

ion.yml(9.7 KB)

### Evaluator-Optimizer

评估者-优化者模式中，调用一个 LLM 生成响应内容，而另一个 LLM 在循环中提供评估和反馈，直到评估被接受通过。

![](https://cdn.nlark.com/yuque/0/2025/png/5378072/1763641767751-fab2858c-6593-4126-8d37-fc9e7f4d7836.png)

以下流程中，我们增加了一个循环，在循环中不断优化和润色文章内容。

![](https://cdn.nlark.com/yuque/0/2025/png/5378072/1763641767833-e546269f-02df-43b5-ab0c-73081625e67a.png)

DSL内容（可直接导入Dify）：

Evaluator-Optimi

zer.yml(18.0 KB)

### Orchestrator-Workers

在协调器-工作者模式中，一个中央协调者 LLM 动态分解任务，将其委派给工作者 LLM，并综合它们的结果。

![](https://cdn.nlark.com/yuque/0/2025/png/5378072/1763641768218-21e2b9a9-2fb0-4dbb-95cc-1a9c215eff65.png)
# ：更多大模型学习资源+V备用fee1024
