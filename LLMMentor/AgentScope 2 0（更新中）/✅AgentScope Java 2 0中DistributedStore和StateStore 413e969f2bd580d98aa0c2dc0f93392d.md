# ✅AgentScope Java 2.0中DistributedStore和StateStore

---

## title: ✅AgentScope Java 2.0中DistributedStore和StateStore · 云效 Thoughts · 企业级知识库
url: [https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6ac74a4574e403000133ffbe](https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6ac74a4574e403000133ffbe)
publishedTime:

## ✅AgentScope Java 2.0中DistributedStore和StateStore

前面我们分别介绍过DistributedStore和StateStore，他们是都和做持久化有关系的。那么他们各自的作用和区别是什么呢？

通过查看他们的代码，你就能发现，StateStore其实是DistributedStore中的一个成员变量：

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1791462414951-56dab21b-e6c6-4152-bae5-9f2d94d96459.png)

拿MysqlDistributedStore举例：

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1791462414941-c08587e6-59db-40f4-99ab-4492442046c5.png)

所以， `stateStore` 是做会话持久化的“单一组件”， `DistributedStore` 是“包含 stateStore 在内的"一站式配置包"。DistributedStore.java 接口共 9 个组件方法：

|  |  |  |
| --- | --- | --- |
| 组件 | 必填 | 作用 |
| `agentStateStore()` | 是 | 就是 `AgentStateStore` —— 会话状态持久化 |
| `baseStore()` | 是 | 工作区文件系统 KV： `MEMORY.md` 、 `memory/` 、 `skills/` 、 `sessions/` 路由到共享存储（支撑 `RemoteFilesystemSpec` ），还兼任 subagent 注册表、周期任务门、SkillUsageStore 的后端 |
| `sandboxSnapshotSpec()` | 否（默认 Noop） | Docker/K8s 沙箱工作区快照，跨调用恢复 |
| `sandboxExecutionGuard()` | 否（默认 noop） | 多副本下沙箱执行的分布式锁 |
| `messageBus()` | 否 | 收件箱消息投递 / 会话事件流（如 Redis Pub/Sub） |
| `asyncToolRegistry()` | 否 | 异步工具执行追踪 |
| `taskRepository()` | 否 | 子代理后台任务的分布式持久化 |
| `sessionTurnGate()` | 否 | 多副本下每会话轮次串行化 |
| `teamClient()` | 否 | AgentTeams 协调 |

DistributedStore 本质上是把 stateStore 作为其中一个成员统一供给；如果你同时显式调了.stateStore(redisStore) 和.distributedStore(...)，显式的 stateStore 会被优先使用。但是，配了 distributedStore 后其实也无需再单独配 stateStore了。

```
// ── 方式 A：只要会话状态持久化（轻量，单机或仅状态共享）──
HarnessAgent.builder()
    .name("my-agent")
    .model(model)
    .stateStore(RedisAgentStateStore.builder().lettuceClient(redis).build())
    .build();

// ── 方式 B：多副本生产推荐，一行搞定状态 + 文件 + 沙箱 + 消息总线 ──
DistributedStore store = RedisDistributedStore.fromJedis(new JedisPooled("redis://localhost:6379"));
HarnessAgent.builder()
    .name("my-agent")
    .model(model)
    .distributedStore(store)                        // 内部自动 stateStore(=store.agentStateStore())
    .filesystem(new RemoteFilesystemSpec()          // baseStore 自动注入
            .isolationScope(IsolationScope.USER))
    .build();

// ── 方式 C：混搭 —— 状态/文件用 MySQL, 锁/快照用 Redis ──
DistributedStore mixed = DistributedStore.builder()
    .agentStateStore(mysql.agentStateStore())
    .baseStore(mysql.baseStore())
    .sandboxSnapshotSpec(redis.sandboxSnapshotSpec())
    .sandboxExecutionGuard(redis.sandboxExecutionGuard())
    .build();

Plain Text
```

![](https://g.alicdn.com/aone-tb/thoughts-front/images/no-search-result.c0ec38f7.png)

你可以将零散的思绪与文字先整理为草稿

添加子内容
# ：更多大模型学习资源+V备用fee1024
