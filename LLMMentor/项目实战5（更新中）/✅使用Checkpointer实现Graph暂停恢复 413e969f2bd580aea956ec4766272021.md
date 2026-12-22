# ✅使用Checkpointer实现Graph暂停恢复

---

## title: ✅使用Checkpointer实现Graph暂停恢复 · 云效 Thoughts · 企业级知识库
url: [https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6adc53e351b14400014ba790](https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6adc53e351b14400014ba790)
publishedTime:

## ✅使用Checkpointer实现Graph暂停恢复

`state` 是图运行时各节点共享的数据；Checkpointer 则负责把图执行的检查点持久化。

可以把二者理解为：state 是“当前流程数据”，Checkpointer 是“让这份数据和流程位置能够在暂停或进程退出后找回来”的存储机制。

有了 Checkpointer，LangGraph 可以按线程读取某次运行的状态快照与中断信息。用户在字段确认、合规复核等节点等待人工输入时，服务暂停执行并返回待办；收到答复后，服务以相同 `thread_id` 和 `Command(resume=...)` 恢复原流程，而不必从文件上传和发票抽取重新开始。应用进程重启后，持久化后端中的 checkpoint 仍可供恢复使用。

Checkpointer 不负责决定业务规则、鉴权或保存所有业务数据。它保存的是图运行快照和恢复所需的执行信息，不能替代业务数据库中的报销单、发票、审计记录，也不应把数据库连接、对象存储客户端等运行时依赖塞进图状态。

ReimbursementService.start() 在服务启动时调用 \_open_checkpointer() 创建 saver，然后将它传给 build_graph(checkpointer=saver) 编译图。连接和线程锁由 AsyncExitStack 管理，在服务关闭时统一释放。

**当前是支持了AsyncPostgresSaver的，因为默认的AsyncSqliteSaver无法支持分布式场景。**

### thread_id 如何定位流程

LangGraph 通过 `configurable.thread_id` 区分不同的图执行线程。用户在发起报销时，如果调用方未提供 `thread_id` ，服务使用 `report_id` 作为线程 ID，并把它记录在报销单中。执行图时传入：

```
config = {"configurable": {"thread_id": thread_id}}

Python
```

后续读取快照、查询待办和恢复流程都使用同一个 `thread_id` 。因此它是 checkpoint 定位的关键：相同 ID 表示继续读取同一条图执行历史，不同报销流程应使用不同 ID。服务在启动新流程前检查该 ID 是否已有 checkpoint 状态，避免误用旧线程；业务库也约束 `thread_id` 与报销单的绑定关系。

### 人工中断、checkpoint 与恢复

#### ✅使用HILP做人工确认

报销流程我们针对很多重复工作做了自动化，但是也有很多系统不应代替用户做决定的环节。 虽然我们的项目使用 OCR/多模态模型抽取票据，用规则和外部服务核验，但它们仍会遇到模糊影像、识别冲突、企业政策边界和审批责任等情况。若所有情况都自动通过，

LLMentor

### 并发恢复与多实例

Checkpointer 提供持久化与按线程读取能力，但它本身不负责把同一个中断的并发答复串行化。因此项目在服务层实现了一个按照 `thread_id` 加锁的线程锁，并让锁覆盖快照读取、答复校验和恢复全过程，避免两个请求同时推进同一图线程。

多实例部署需要所有实例共享 Postgres checkpoint，并配置 Redis 分布式线程锁。

#### ✅在Python中使用Redis分布式锁

同一条报销流程可能同时收到两个恢复请求，例如用户双击确认、旧页面重复提交，或两个服务实例几乎同时接到同一人工答复。如果两个请求都先读取同一个未解决的 checkpoint，再各自执行 Command(resume=...)，就可能重复推进图

LLMentor

![](https://g.alicdn.com/aone-tb/thoughts-front/images/no-search-result.c0ec38f7.png)

你可以将零散的思绪与文字先整理为草稿

添加子内容

删除等操作

添加子内容
# ：更多大模型学习资源+V备用fee1024
