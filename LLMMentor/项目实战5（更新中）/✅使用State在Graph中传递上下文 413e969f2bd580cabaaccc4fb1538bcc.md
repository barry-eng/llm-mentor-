# ✅使用State在Graph中传递上下文

---

## title: ✅使用State在Graph中传递上下文 · 云效 Thoughts · 企业级知识库
url: [https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6ae08d8cc71a890001dbc9ee](https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6ae08d8cc71a890001dbc9ee)
publishedTime:

## ✅使用State在Graph中传递上下文

在 LangGraph 中， `state` 是一次图运行共享的工作上下文：节点从中读取当前业务数据，并返回一个局部更新；图框架把更新合并回状态，再交给后续节点。它像工作流的“数据总线”和“过程内存”，让各节点围绕同一份报销单逐步协作。

我们的项目用 `ExpenseState` 声明这份数据的结构。它是 `TypedDict(total=False)` ，表示所有字段都是可选的：工作流刚启动时只有输入字段，后续节点再逐步补充抽取结果、校验结论和最终报告。节点通常返回 `{"字段名": 新值}` ，而不是自行维护一份彼此隔离的完整状态。

### ExpenseState 字段分组

`app/graph/state.py` 按用途组织状态，新增字段时应先判断它属于哪一类，以及需要何种合并语义。

|  |  |  |
| --- | --- | --- |
| 分组 | 代表字段 | 用途 |
| 输入上下文 | `tenant_id` 、 `report_id` 、 `trip` 、 `employee` 、 `files` | 标识租户和报销单，携带员工、行程及上传文件信息。启动时由 `ReimbursementService` 传入。 |
| 并行抽取通道 | `extracted` 、 `extract_findings` | `extract_one` 的并行任务各自追加识别出的发票、占用冲突发现；汇合后供后续节点处理。 |
| 流程产物 | `invoices` 、 `items` 、 `findings` 、 `tax_facts` | 确认后的发票、费用明细、规则发现、税务查验结果。主要由各阶段节点顺序计算和更新。 |
| 人工交互 | `resolved_answers` 、 `dropped_invoices` 、 `manual_edits` | 保存人工决定、被剔除发票摘要，以及字段确认时的改动记录。 |
| 审批数据 | `policy_warnings` 、 `review_reasons` 、 `finance_review` | 报销人确认的政策警告、触发财务审批的原因、财务审批结果。 |
| 输出 | `report` 、 `summary_text` 、 `submission` 、 `status` | 最终报告文档、摘要、ERP 提交结果和报销单状态。 |
| 控制与诊断 | `stage` 、 `options` 、 `errors` | 当前阶段、运行选项和可汇总的错误记录。 |

这些字段是工作流内部的领域数据契约，通常采用 `schemas.py` 中的 Pydantic 类型（例如 `Invoice` 、 `ExpenseItem` 、 `Finding` 、 `TaxVerifyResult` ），而不是把所有业务对象都压成无结构字典。字典主要用于灵活的选项、人工答复和报告 JSON。

### 一张发票在 state 中的流转

1. 服务层构造初始 payload，包含租户、报销单、行程、员工、文件和选项。
2. `ingest` 检查文件格式并回写可处理文件、报销单 ID、错误和阶段信息。
3. `fan_out_extract` 把文件拆成并行 `Send` 任务；各 `extract_one` 任务把识别结果追加到 `extracted` ，把占用冲突或处理错误写入对应累加通道。
4. `ask_field_confirm` 汇总抽取结果，必要时暂停等待人工修正或剔除，最终写出 `invoices` 。
5. `classify` 、 `compliance` 、 `tax_verify` 等阶段依次在 state 上写入费用项、发现和查验结果；路由函数根据 state 中的结果决定下一节点。
6. 提交、ERP 和报告节点继续更新状态，最终 state 同时用于返回 API 结果和生成报销报告。

### 节点更新与 reducer

节点一般只返回自己负责的字段。LangGraph 默认对同一状态键采用 last-value 语义，适合确定的顺序流程：例如 `classify` 写 `items` ， `compliance` 写 `findings` ，报告节点写 `report` 。

我们是先让并行抽取任务写入专用累加通道，再由汇总节点定稿 `invoices` ，避免多个并行任务争写同一个完整业务列表。

并行结果用 `add` 累加 `builder.fan_out_extract` 为每个文件创建一个 `Send("extract_one", ...)` 任务。每个任务只返回该文件的结果，例如 `{"extracted": [inv]}` 。 `ExpenseState` 将 `extracted` 、 `extract_findings` 和 `errors` 声明为 `Annotated[..., add]` ，所以并行任务的列表结果会追加合并，而不会互相覆盖。

```
file A → extract_one → extracted: [invoice A] ┐
file B → extract_one → extracted: [invoice B] ├→ add reducer → 汇总列表
file C → extract_one → extracted: [invoice C] ┘

Plain Text
```

抽取任务完成后进入 `ask_field_confirm` 汇聚点。它读取完整的 `extracted` ：没有待人工确认的票据时直接写入 `invoices` ；需要确认时中断，恢复后再按人工决定生成最终 `invoices` 。后续分类与校验阶段针对这份定稿列表进行顺序更新。

`dropped_invoices` 使用 `_merge_dropped` ：保留已有记录，再按发票 `id` 追加尚未出现的记录。因为字段确认、合规复核和提交阶段都可能剔除发票，累加同时需要去重，避免同一张票在报告中重复出现。

新增 reducer 字段时，需明确并发写入时如何合并；不要假设并行节点的普通 list/dict 更新会按预期覆盖或拼接。对于只由单节点顺序写入的字段，保持普通 last-value 语义更简单。

### State 与 GraphContext 的边界

`ExpenseState` 保存的是本次业务运行需要流转、暂停后需要恢复的值。数据库和对象存储等运行依赖放在 `GraphContext` ：

|  |  |
| --- | --- |
| 放入 state | 放入 `GraphContext` |
| 发票识别结果、费用项、规则结论、人工决定、流程状态 | 数据库连接/访问对象、对象存储访问对象等运行时依赖 |
| 需要被后续节点读取或随 checkpoint 恢复的数据 | 不属于业务快照、不可作为普通业务值序列化的数据 |

![](https://g.alicdn.com/aone-tb/thoughts-front/images/no-search-result.c0ec38f7.png)

你可以将零散的思绪与文字先整理为草稿

添加子内容

删除等操作

添加子内容
# ：更多大模型学习资源+V备用fee1024
