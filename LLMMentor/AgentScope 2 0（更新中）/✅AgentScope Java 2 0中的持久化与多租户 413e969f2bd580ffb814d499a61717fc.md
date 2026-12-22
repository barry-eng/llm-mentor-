# ✅AgentScope Java 2.0中的持久化与多租户

---

## title: ✅AgentScope Java 2.0中的持久化与多租户 · 云效 Thoughts · 企业级知识库
url: [https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6a855653c71a890001a16105](https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6a855653c71a890001a16105)
publishedTime:

## ✅AgentScope Java 2.0中的持久化与多租户

前面介绍记忆的时候，我们提到过AgentState，其实ASJ 2中的持久化与多租户，都是靠AgentState和AgentStateStore来实现的（代替了1.0中的Memory）

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1791462365619-9fcf9fc9-352a-40a9-bfcc-9b2ab2eb15a2.png)

- **持久化** ：Agent 的运行时状态（对话历史、工具状态、任务/规划上下文等）被封装为 `AgentState` ，通过 `AgentStateStore` 序列化到文件 / Redis / 数据库，实现 **重启恢复、跨节点共享** 。
- **多租户** ：所有状态以 `(userId, sessionId)` 二元组为唯一槽位（slot）寻址。 `userId=null` 表示匿名/单租户，自动归入 `__anon__` 命名空间。不同用户、不同会话的状态 **天然隔离** 。

## 持久化

### AgentState

AgentState是ASJ 2中单个Agent会话的 **完整可恢复快照** ，包含：

|  |  |  |
| --- | --- | --- |
| 字段 (JSON key) | 类型 | 说明 |
| `session_id` | String | 会话 ID（未指定时自动生成 32 位 hex） |
| `user_id` | String | 用户 ID |
| `summary` | String | 滚动摘要（上下文压缩用） |
| `context` | List<Msg> | **对话消息历史** （2.0 中记忆的权威位置） |
| `reply_id` | String | 每轮回复的唯一标识 |
| `cur_iter` | int | 当前 ReAct 推理迭代计数 |
| `shutdown_interrupted` | boolean | JVM 关闭中断标志 |
| `permission_context` | Object | 权限模式上下文 |
| `tool_context` | Object | 工具组激活状态 |
| `tasks_context` | Object | 任务（tasks）上下文 |
| `plan_mode_context` | Object | 规划模式上下文 |

### AgentStateStore

AgentStateStore是一个关于持久化的定义的接口，所有方法都显式接收 (userId, sessionId)，由实现类决定如何组合成存储 key。

```
public interface AgentStateStore {
    long UNVERSIONED = -1L;   // 不支持版本的后端 / CAS 冲突时返回

    // 单值状态：整体替换
    void save(String userId, String sessionId, String key, State value);
    // 列表状态：实现决定增量 or 全量（调用方始终传全量列表）
    void save(String userId, String sessionId, String key, List<? extends State> values);

    <T extends State> Optional<T> get(String userId, String sessionId, String key, Class<T> type);
    <T extends State> List<T> getList(String userId, String sessionId, String key, Class<T> itemType);

    // —— 乐观并发控制（CAS）——
    default boolean supportsVersioning() { return false; }
    default <T extends State> VersionedState<T> getVersioned(String userId, String sessionId,
                                                             String key, Class<T> type);
    default long saveIfVersion(String userId, String sessionId, String key,
                               State value, long expectedVersion);

    boolean exists(String userId, String sessionId);
    void delete(String userId, String sessionId);
    default void delete(String userId, String sessionId, String key);
    Set<String> listSessionIds(String userId);   // userId=null 列出匿名会话
    default void close() {}
}
Plain Text
```

AgentStateStore基于不同的存储介质，支持以下多种实现：

|  |  |  |  |
| --- | --- | --- | --- |
| 实现 | 模块 | 要点 | 适用场景 |
| `InMemoryAgentStateStore` | agentscope-core | `Map<user, Map<sessionId, SessionData>>` ，支持版本化 | 单测、单进程 |
| `JsonFileAgentStateStore` | agentscope-core | 目录树 + JSON/JSONL 文件， **HarnessAgent 默认** | 本地开发、单机 |
| `RedisAgentStateStore` | agentscope-extensions-redis | `{prefix}{user}/{sessionId}:{key}` ，Lua 脚本 CAS | **多副本生产默认** |
| `MysqlAgentStateStore` | agentscope-extensions-mysql | 单表 + slotId 列 + version 列 | 复用现有 MySQL |
| `PostgresAgentStateStore` | agentscope-extensions-postgresql | schema `agentscope` ，同上 | 复用现有 PG |
| `JdbcAgentStateStore` | agentscope-extensions-jdbc | 通用 JDBC（含 H2 测试） | 其他关系库 |
| `MongoAgentStateStore` | agentscope-extensions-mongodb | Mongo Collection | Mongo 技术栈 |
| `OssAgentStateStore` | agentscope-extensions-oss | 对象存储 | 阿里云生态 |

ReActAgent 的自动持久化生命周期

在 Builder 上配置 `.stateStore(...)` （可选 `.defaultSessionId(...)` ）后，Agent 全自动完成三段式持久化， **无需手动调用 save/load** ：

1、在每一次执行call()/stream()的过程中，会自动调用stateStore的get方法，获取到之前保存过的AgentState。

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1791462384286-91dc21e4-e24d-4302-9147-f5918b802a24.png)

2、每次 call()/stream() 正常/异常结束后，会调用stateStore.saveIfVersion来保存对应的记忆内容。

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1791462384221-6f1d6478-f96f-4e02-84b7-b8e696e6b1bb.png)

3、在应用运行过程中如果被shutdown了，有个兜底机制，可以通过hook来完成一次记忆的保存。

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1791462384216-93331275-1886-4cd8-a682-1ca74f4c9f15.png)

## 多租户

在ASJ 2.0中，定义了固定的槽位——(userId, sessionId)，所有的和持久化相关的操作都离不开这两个字段。

- `sessionId` ：必填非空，标识一次会话/对话。
- `userId` ：可选。 `null` = 匿名/单租户（CLI、测试），所有匿名会话统一归入 `__anon__` 命名空间，避免与名为空的用户冲突。

每个持久化后端实现自行组合槽位标识：

|  |  |
| --- | --- |
| 后端实现 | 槽位物化形式 |
| InMemory | 外层 Map key = `normalizeUser(userId)` ，内层 = sessionId |
| JsonFile | 目录层级 \`/<userId |
| Redis | slotId = `__anon__ 或 userId + "/" + sessionId` ，拼进 key 前缀 |
| MySQL/PG/JDBC/Mongo | slotId 直接作为 `session_id` 列/字段值 |

### 运行时传递：RuntimeContext

持久化槽位在 **每次调用时** 通过 `RuntimeContext` 指定：

```
RuntimeContext ctx = RuntimeContext.builder()
                .sessionId("demo-session1").userId("Hollis").build();

agent.call(msg, ctx);
Plain Text
```

前面我们讲过了，AgentStateStore的所有方法都会带有sessionId和userId，只要在做读写的时候都把这个两个条件带上，就天然具备这多租户隔离的能力了。

![](https://g.alicdn.com/aone-tb/thoughts-front/images/no-search-result.c0ec38f7.png)

你可以将零散的思绪与文字先整理为草稿

添加子内容
# ：更多大模型学习资源+V备用fee1024
