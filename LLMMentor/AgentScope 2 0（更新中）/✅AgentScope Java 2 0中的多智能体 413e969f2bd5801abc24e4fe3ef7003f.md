# ✅AgentScope Java 2.0中的多智能体

---

## title: ✅AgentScope Java 2.0中的多智能体 · 云效 Thoughts · 企业级知识库
url: [https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6ad0adb4a7c8ff000165bd71](https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6ad0adb4a7c8ff000165bd71)
publishedTime:

## ✅AgentScope Java 2.0中的多智能体

**ASJ 2.0 彻底移除了1.0中Agent的显式编排** 。比如 `SequentialPipeline` 、 `FanoutPipeline` 。取而代之的是 **LLM 自主驱动的子Agent模式** ：编排决策从编译期挪到了运行期，由模型在推理循环中决定"要不要派一个子Agent、派谁、同步还是异步"。

另外，1.0中的Agent as Tool这种把子智能体当做工具调用的体系保留了下来。这块就不重复介绍了，主要介绍下2.0中新增的LLM自驱子Agent模式。

## 为什么要创建子Agent？解决什么问题？

**1.上下文隔离——最核心的动机。** 重上下文任务（读 50 个文件、全文检索）如果主Agent自己干，几十万 token 的原始材料会塞满主线程上下文，挤掉真正重要的对话历史还烧钱。子Agent在 **独立会话** 里消化这些材料，只有最终结论回传——主线程始终干净。这就是“派临时工”哲学： **干完即弃，只交报告**

**2.并行加速。** 同一轮的多个同步 spawn 默认并行执行（Toolkit `parallel=true` ）——“同时派三个调研员分头查，最后汇总”不需要任何额外代码，模型一轮发三个工具调用即可。

**3.专业化与最小权限。** 每个子Agent类型可以有：专属系统提示词、更便宜或更强的模型（ `model("qwen3-max")` 覆盖）、收窄的工具白名单、ISOLATED workspace（防写坏主工作区）、DENY 规则继承与 Plan Mode 传播（防借子Agent越权）。 **权限边界按角色定制** ，而不是全Agent共享一个大工具箱。

**4.设计哲学层面——把编排从编译期挪到运行期。** 1.0 的 `SequentialPipeline` / `Team` 要求开发者 **预先知道** 所有协作模式并写死在代码里；但真实任务结构经常无法预知（用户问题千变万化，该拆成几步、拆给谁，只有看到任务才知道）。2.0 的答案：注册一批能力各异的子Agent类型 + 一套 spawn 工具， **让模型在运行时自主编排** 。

## 什么情况下会创建子Agent？

**决策者是 LLM 本身，不是代码** ——这是 2.0 与 1.0 最大的区别。没有 `pipeline.add(researchAgent)` 这样的编排代码，而是：

1. **装配阶段** （开发者只做这一步）： `HarnessAgent.build()` 时只要 `!disableSubagents && model != null && !leafSubagent` ，就自动挂上 `SubagentsMiddleware` ，注册 `agent_spawn` 等工具，并向系统提示注入 `SUBAGENT_SECTION_TEMPLATE` ；
2. **运行阶段** （模型决策）：模型在 ReAct 推理循环中读到系统提示里的“何时该用子Agent”指南，自行判断并发起 `agent_spawn` 工具调用。

系统提示模板明确教了模型 **适合派** 的场景：

- 可 **完全隔离委派** 的多步任务（不需要中途看结果、不需要用户参与）；
- 可 **并行执行** 的多个子任务；
- **上下文很重** 的子任务——原始材料会污染主线程对话。

以及 **不该派** 的场景：几次工具调用就能搞定的小事；需要看到中间步骤或中途交互的任务。

也就是说：用户问“帮我调研 LLM agent 最新趋势”，模型看到自己有一个 `researcher` 类型的子Agent可用，判断这活儿“重上下文、可隔离”，于是发起 spawn——这一切发生在运行时，开发者没有写过一行“何时调用 researcher”的代码。

## 如何创建的？

整个派生过程横跨三个时间点：构建期（HarnessAgent.build()）、推理期（LLM 决策）、工具执行期。逐一展开：

|  |  |  |  |  |
| --- | --- | --- | --- | --- |
| 阶段 | 触发时机 | 执行者 | 关键动作 | 核心类 |
| 一 声明注册 | `build()` | 框架 | 三来源合并声明 → 生成工厂（快照父配置）→ volatile 注册表 →系统提示注入 → 注册工具 | `HarnessAgentBuilderSupport` / `DefaultAgentManager` / `SubagentsMiddleware` |
| 二 决策调用 | 推理循环 | **LLM** | 读系统提示委派指南 → 发起 `agent_spawn(agent_id, task, ...)` | Toolkit |
| 三 校验实例化 | 工具执行 | 框架 | 深度校验 → 注册表查找（PRIMARY 拒绝）→ 实例化（克隆父配置+声明覆盖）→ 会话隔离 → 安全传播 → 同步/异步调度 | `AgentSpawnTool` / `SubagentFactory` |
| 四 结果回传 | 下一轮推理前 | 框架 | 终态任务以 `<system-reminder>` 投递 → 推理成功后标记已投递 | `SubagentsMiddleware` |

### 阶段一：构建期 —— 声明注册，不产生任何实例

`HarnessAgent.build()` 时，框架完成子代理体系的装配：

**1.汇集类型声明。** 三个来源合并为 `List<SubagentEntry>` （ `HarnessAgentBuilderSupport.buildSubagentEntries` ）：

- 程序式： `builder().subagent(SubagentDeclaration)` 提交的声明列表；
- 文件式： `AgentSpecLoader.loadFromDirectory` 扫描 workspace 的 `subagents/*.md` （YAML front matter，非递归）；
- 内置项：框架自动注册一个 `general-purpose` 声明（与主代理同能力的通用委派类型），即使不写任何声明也可用。

`SubagentEntry` 是四元组 `(name, description, factory, declaration)` ——即 **类型标识 + 面向 LLM 的描述 + 实例化工厂 + 原始声明** 。

**2.生成实例化工厂。** 每个声明经 `buildDeclaredFactory` 包装为一个 `SubagentFactory` 。工厂闭包在构建期 **快照父代理的 30 余项配置** （模型、Toolkit 副本、权限上下文、沙箱规格、AgentStateStore、Plan Mode 配置、执行超时等），运行时按声明做增量覆盖。这决定了子代理的构造方式： **克隆父代理配置 + 声明覆盖，而非独立构造** 。

**3.交给注册表管理。** `SubagentEntry` 列表装入 `DefaultAgentManager` ——内部是两个 volatile 不可变 Map（ `agentFactories` / `declarations` ）。动态模式下每推理步经 `replaceAgents()` 原子换快照，并发读只会看到完整的新表或旧表。

**4.注入系统提示。** `SubagentsMiddleware` 将注册表渲染为系统提示中的 `## Subagents` 段（ `renderSubagentSection` ：每个未隐藏、非 PRIMARY 的类型输出一行 `- `name`: description` ，同时注入 `agent_spawn` 等工具的使用规范（何时该/不该委派）。 **这是 LLM 感知子代理类型的唯一途径** —— `description` 的受众就是决策模型。

**5.注册工具。** `AgentSpawnTool` 、 `TaskTool` 、 `WaitAsyncResultsTool` 挂入 Toolkit。装配条件：`!leafSubagent && !disableSubagents && model != null` 。

### 阶段二：推理期 —— LLM 发起一次工具调用

模型在 ReAct 循环中读到系统提示的委派指南，判断当前任务符合“可完全隔离、上下文重、可并行”标准后，产出标准工具调用：

```
agent_spawn(agent_id="researcher", task="...", label="r1", timeout_seconds=30)
Plain Text
```

模型可决定的参数只有五个： **类型** （agent_id，必须存在于注册表）、 **任务内容** （task，现场生成）、 **label** （引用别名）、 **timeout_seconds** （同步/异步）、 **expose_to_user** 。类型的能力边界（提示词、工具、模型）不在可决定范围内。

### 阶段三：工具执行期 —— 校验、实例化、调度

`AgentSpawnTool` 依次完成三件事：

1. **校验** ：嵌套深度不超上限（ `MAX_SPAWN_DEPTH=3` ）； `agent_id` 必须在注册表中，且非 `PRIMARY` （PRIMARY 声明只能作主代理入口，不可被派生）；
2. **实例化** ：执行工厂创建子代理——克隆父配置并按声明覆盖，分配 **独立 sessionId** （与父会话完全隔离），并将父的 Plan Mode 只读状态与 DENY 权限规则传播给子代理； `persistSession=true` 时句柄由 `(父会话, 类型, label)` 确定性哈希生成，同参重入直接复用已有实例；
3. **调度** ：按 `timeout_seconds` 分岔——

```
= 0（异步）  → 提交 TaskRepository，立即返回 task_id
> 0（同步）  → 等待完成，直接返回结果全文
               └─ 超时 → 不中断执行，自动晋升为后台任务
                        返回 status: timeout_promoted + task_id（工作不丢失）
Plain Text
```

响应固定携带三行元信息： `agent_key` （多轮续聊句柄，与 task_id 是两个东西）、 `agent_id` 、 `session_id` 。

### 阶段四：结果回传 —— 中间件自动投递

异步任务完成后 **无需模型轮询** 。 `SubagentsMiddleware.onReasoning` 在每轮推理前：

1. `findPendingDeliveries` 捞出已终态未投递的任务，构造 `<system-reminder>` 消息注入本轮输入；
2. 单次最多聚合 `MAX_DELIVERIES_PER_REMINDER = 10` 条，超出附 "... and N more"；
3. **推理成功完成后** 才 `markDelivered` ——先投递后标记，保证崩溃时消息可重推而不丢失；
4. 未投递的在途任务以摘要形式列入系统提示（ `buildTaskSummary` ，L685-727，上限 `MAX_TASK_SUMMARY_ENTRIES = 10` ）。

需要多轮交互时用 `agent_send(agent_key 或 label, message)` ；需要屏障语义（下一步依赖一组任务全部完成）时用 `wait_async_results(task_ids=...)` 或 `wait_all=true` ，结果直接嵌入工具输出。

### LLM自己创建新Agent

上面介绍的是，子智能体不是LLM自己创建出来的，是开发者提前设计好了，放到workspace中了（其中一种方式），LLM决策是否需要用的。还有个例外：

agent_generate 工具（需 enableAgentGenerateTool 显式开启，默认关）允许模型自己生成新的子代理 spec：自然语言描述 → kebab-case 名校验 + 查重 + dry_run 预览 → 写入 subagents/<name>.md → 下一个推理步被 DynamicSubagentsMiddleware 动态重载拾取，之后就能 spawn 了。

[✅AgentScope Java 2.0中的多智能体](%E2%9C%85AgentScope%20Java%202%200%E4%B8%AD%E7%9A%84%E5%A4%9A%E6%99%BA%E8%83%BD%E4%BD%93%20413e969f2bd5801abc24e4fe3ef7003f.md)

![](https://g.alicdn.com/aone-tb/thoughts-front/images/no-search-result.c0ec38f7.png)

你可以将零散的思绪与文字先整理为草稿

添加子内容
# ：更多大模型学习资源+V备用fee1024
