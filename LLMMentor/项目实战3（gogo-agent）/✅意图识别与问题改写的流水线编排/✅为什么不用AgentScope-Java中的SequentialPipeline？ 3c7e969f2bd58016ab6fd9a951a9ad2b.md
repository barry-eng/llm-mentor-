# ✅为什么不用AgentScope-Java中的SequentialPipeline？

---

## title: ✅为什么不用AgentScope-Java中的SequentialPipeline？ · 云效 Thoughts · 企业级知识库
url: [https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6a7546583fb9180001e395d1](https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6a7546583fb9180001e395d1)
publishedTime:

## [✅为什么不用AgentScope-Java中的SequentialPipeline？](%E2%9C%85%E4%B8%BA%E4%BB%80%E4%B9%88%E4%B8%8D%E7%94%A8AgentScope-Java%E4%B8%AD%E7%9A%84SequentialPipeline%EF%BC%9F%203c7e969f2bd58016ab6fd9a951a9ad2b.md)

ASJ中提供了Agent编排的工具，被定义为Pipeline

```
public interface Pipeline<T> {
    Mono<T> execute(Msg input);
    Mono<T> execute(Msg input, Class<?> structuredOutputClass);

    default Mono<T> execute()                          { return execute((Msg) null); }
    default Mono<T> execute(Class<?> structuredOutput) { return execute(null, structuredOutput); }
    default String getDescription()                    { return getClass().getSimpleName(); }
}
Plain Text
```

他有两个重要实现，分别是SequentialPipeline（一进一出）和FanoutPipeline（一进多出）。

```
public class SequentialPipeline implements Pipeline<Msg> {
    public SequentialPipeline(List<AgentBase> agents);
    public Mono<Msg> execute(Msg input);        // 注意：单个 Msg
    public Mono<Msg> execute(Msg input, Class<?> structuredOutputClass);
}
Plain Text
```

`SequentialPipeline` 是串行链式执行的， `Input → Agent1 → Agent2 → ... → AgentN → Output` ，上一个的输出 `Msg` 直接作为下一个的输入。

```
public class FanoutPipeline implements Pipeline<List<Msg>> {
    public FanoutPipeline(List<AgentBase> agents, boolean enableConcurrent, Scheduler scheduler);
    public Mono<List<Msg>> execute(Msg input);   // 同一输入广播给 N 个 agent
}
Plain Text
```

`FanoutPipeline` 是扇出并行的， `Input → [Agent1, Agent2, ..., AgentN] → [Out1, Out2, ..., OutN]` ， **同一个输入** 分发给所有 Agent，聚合成 `List<Msg>` 。

这两个实现是 **固定拓扑** 的：没有条件分支、没有循环、没有重试、没有中间态注入，SequentialPipeline 连 stream() 都没有。

而我们的AgentPipelineService里面的编排逻辑显然不适合。

|  |  |
| --- | --- |
| AgentPipelineService职责 | Pipeline能做么 |
| 每步传 List<Msg>（MasterAgent 收 \[SYSTEM改写, SYSTEM意图,...原始历史\]，见 buildMasterInput / buildSubAgentInput） | ❌ execute 只收单个 Msg，多消息上下文表达不出来 |
| 步间数据变换：parseRewrittenQuestion 从改写 JSON 抽 rewritten_question 再重建 USER Msg | ❌ 上一步的 output Msg 会原样（整个 JSON 文本）喂给下一步 |
| 条件分支：L1/L2 命中跳过改写； | ❌ agents 是固定 List，无 router / skip 语义 |
| 每步后 isInterruptRecovery 短路 + TOOL_SUSPENDED 判定 | ❌ 无早退。更糟的是暂停态 Msg 会被当正常输出继续喂给下一个 agent，human-in-the-loop 会跑飞 |

![](https://g.alicdn.com/aone-tb/thoughts-front/images/no-search-result.c0ec38f7.png)

你可以将零散的思绪与文字先整理为草稿
# ：更多大模型学习资源+V备用fee1024
