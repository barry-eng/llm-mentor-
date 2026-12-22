# ✅非ReActAgent如何做Session持久化（已废弃）

---

## title: ✅非ReActAgent如何做Session持久化（已废弃） · 云效 Thoughts · 企业级知识库
url: [https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6a5e0000c71a8900017cf153](https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6a5e0000c71a8900017cf153)
publishedTime:

## ✅非ReActAgent如何做Session持久化（已废弃）

**废弃原因：**

**1、问题改写采用读取chat_message的方案代替读取session的形式。**

[https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6a74b80d51b1440001063d80](https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6a74b80d51b1440001063d80)

**2、意图识别基于问题改写后的结果做识别即可，无需持久化session，多轮对话的融合交给问题改写统一做即可。**

**以下内容已被上面的新方案替代>**

### 非ReActAgent的Agent如何持久化Session

无状态 Agent，比如我们的QueryRewritingAgent、IntentRecognitionAgent 这类"单次调用、不持有 Memory"的分析型 Agent。我们也需要针对他们做session的持久化，但是这类Agent他并不是StateModule，无法直接做session的读取和存储。

于是，我们在SessionPersistenceHook需要针对这种情况做特殊处理，就是下面的else部分的代码（if中的代码我们在前面session持久化章节讲过了）

```
if (event.getAgent() instanceof ReActAgent reActAgent) {
    persistReActAgent(event, reActAgent, sessionKey, sessionId, agentName, resuming);
} else if (event.getAgent() instanceof AgentBase) {
    // 非 ReActAgent 的普通 AgentBase（QueryRewritingAgent / IntentRecognitionAgent）：
    // 本身不持有 Memory，StateModule#saveTo/loadIfExists 默认是 no-op，
    // 改为直接操作 Session 原始 List<Msg> 接口，自行维护一份历史消息。
    persistStatelessAgent(event, sessionKey, sessionId, agentName, resuming);
} else {
    logger.debug("[SessionPersistence] Agent {} 非 AgentBase 形态，跳过 Session 持久化: sessionId={}", agentName, sessionId);
}
Plain Text
```

前面我们讲ReActAgent的实现的时候，session的读取是基于 `reActAgent.loadIfExists(session, sessionKey);` 的，session的更新是基于 `memory.saveTo(session, sessionKey);` 的。

而这两个东西，都是ReActAgent才有的，我们的意图识别/问题改写并不是ReActAgent，所以没办法直接就这么丝滑的完成session的读写，于是就需要单独实现，就是上面代码中我们自己实现的persistStatelessAgent，看下代码：

```
/**
     * 非 ReActAgent 的 AgentBase（单次调用型分析 Agent，如 QueryRewritingAgent、IntentRecognitionAgent）
     * 的 Session 持久化。
     *
     * <p>这类 Agent 每次 {@code doCall} 都是「系统提示词 + 本轮输入」的一次性调用，自身不维护 Memory，
     * 因此这里绕开 StateModule（默认 no-op），直接读写 {@link Session} 的原始消息列表：
     * <ul>
     *   <li>{@link PreCallEvent}：读取此前累计的历史消息，与本轮输入拼接后写回
     *       {@link PreCallEvent#setInputMessages}，使 {@code doCall} 能感知历史上下文；</li>
     *   <li>{@link PostCallEvent}：取出 PreCall 阶段暂存的「历史 + 本轮输入」，追加本轮回复后
     *       整体写回 Session，供下一轮加载；超过 {@link #MAX_HISTORY_MESSAGES} 时从头部裁剪。</li>
     * </ul>
     */
    private void persistStatelessAgent(HookEvent event, String sessionKey, String sessionId,
                                       String agentName, boolean resuming) {
        SessionKey key = SimpleSessionKey.of(sessionKey);

        if (event instanceof PreCallEvent preCallEvent) {
            if (resuming) {
                logger.debug("[SessionPersistence] 恢复暂停 Agent，跳过历史记忆加载: sessionId={}, agent={}", sessionId, agentName);
                return;
            }
            List<Msg> history = session.exists(key)
                    ? session.getList(key, MEMORY_MESSAGES_KEY, Msg.class)
                    : List.<Msg>of();
            List<Msg> merged = new ArrayList<>(history);
            merged.addAll(preCallEvent.getInputMessages());
            if (!history.isEmpty()) {
                preCallEvent.setInputMessages(merged);
                logger.debug("[SessionPersistence] 已加载历史记忆（无状态 Agent）: sessionId={}, agent={}, historySize={}",
                        sessionId, agentName, history.size());
            }
            // 暂存本轮「历史 + 输入」，供 PostCall 追加回复后一并写回 Session
            pendingStatelessInput.put(sessionKey, merged);
        } else {
            PostCallEvent postCallEvent = (PostCallEvent) event;
            List<Msg> merged = pendingStatelessInput.remove(sessionKey);
            List<Msg> newHistory = merged != null ? new ArrayList<>(merged) : new ArrayList<>();
            newHistory.add(postCallEvent.getFinalMessage());
            if (newHistory.size() > MAX_HISTORY_MESSAGES) {
                newHistory = new ArrayList<>(
                        newHistory.subList(newHistory.size() - MAX_HISTORY_MESSAGES, newHistory.size()));
            }
            session.save(key, MEMORY_MESSAGES_KEY, newHistory);
            logger.debug("[SessionPersistence] 已保存对话记忆（无状态 Agent）: sessionId={}, agent={}, size={}",
                    sessionId, agentName, newHistory.size());
        }
    }

Plain Text
```

在这个方法中，我们通过以下方式获取和保存的session：

```
List<Msg> history = session.exists(key)
        ? session.getList(key, MEMORY_MESSAGES_KEY, Msg.class)
        : List.<Msg>of();
Plain Text
```

```
session.save(key, MEMORY_MESSAGES_KEY, newHistory);
Plain Text
```

### 非LLM调用如何持久化记忆

以上是针对意图识别/问题改写的在Agent运行过程中的Session的持久化。但是还有一条链路，那就是我们的意图识别，有的时候可能是通过L1/L2这种规则做的识别，不经过LLM的，那么他就不会走到这个Hook里面。

#### ✅基于规则+RAG+LLM构建三层意图识别

意图识别嘛，把用户的话丢给大模型，让它输出一个分类 JSON 不就行了？能跑，但是实际企业里面用起来，这个"纯 LLM"方案有三个致命成本： gogo-agent 的解法是把意图识别做成一条短路流水线：先用最便宜、最快、最确定的手段试，试

LLMentor

所以我们需要提供一个口子，当 **快路径** （如意图直接命中、跳过了某无状态 Agent 的真实 call()）也想让该 Agent"以为自己被调用过"，可合成一对 USER→ASSISTANT 消息写入其历史，存储契约与上面完全一致，下一轮 PreCall 能无缝加载。

那就是我们的 appendStatelessHistory(sessionId, agentName, userMsg, assistantMsg)的实现：

```
/**
 * 对外暴露的「无状态 Agent 影子历史追加」接口。
 *
 * <p>适用于快路径（例如 L1/L2 意图命中）绕过了某个无状态 Agent 的实际 {@code call()}，
 * 却又希望下一轮该 Agent 依然能读到本轮上下文的场景：调用方可以合成一对
 * {@code USER → ASSISTANT} 消息，通过本方法写入对应 Agent 的 Session 历史，
 * 效果等价于该 Agent 真正被调用过一次。
 *
 * <p>存储契约与 {@link #persistStatelessAgent} 完全一致（同 key、同 MEMORY_MESSAGES_KEY、
 * 同 MAX_HISTORY_MESSAGES 裁剪），因此下一轮 {@link PreCallEvent} 能被无缝加载。
 *
 * @param sessionId  对话会话 ID
 * @param agentName  目标无状态 Agent 名（如 {@code QueryRewritingAgent}）
 * @param userMsg    合成的用户消息（不能为 null）
 * @param assistantMsg 合成的 Agent 回复消息（不能为 null）
 */
public void appendStatelessHistory(String sessionId, String agentName, Msg userMsg, Msg assistantMsg) {
    if (sessionId == null || agentName == null || userMsg == null || assistantMsg == null) {
        return;
    }
    String sessionKey = sessionId + ":" + agentName;
    SessionKey key = SimpleSessionKey.of(sessionKey);
    try {
        List<Msg> history = session.exists(key)
                ? session.getList(key, MEMORY_MESSAGES_KEY, Msg.class)
                : List.<Msg>of();
        List<Msg> newHistory = new ArrayList<>(history);
        newHistory.add(userMsg);
        newHistory.add(assistantMsg);
        if (newHistory.size() > MAX_HISTORY_MESSAGES) {
            newHistory = new ArrayList<>(
                    newHistory.subList(newHistory.size() - MAX_HISTORY_MESSAGES, newHistory.size()));
        }
        session.save(key, MEMORY_MESSAGES_KEY, newHistory);
        logger.debug("[SessionPersistence] 已追加影子历史（无状态 Agent）: sessionId={}, agent={}, size={}",
                sessionId, agentName, newHistory.size());
    } catch (Exception e) {
        logger.warn("[SessionPersistence] 追加影子历史失败 sessionId={}, agent={}: {}",
                sessionId, agentName, e.getMessage());
    }
}
Plain Text
```

**暂存用** **ConcurrentHashMap<String, List<Msg>> pendingStatelessInput** ：跨 PreCall→PostCall 传递本轮合并结果。若调用被中断导致 PostCall 未触发，残留条目会在该 key 下次成功 PreCall 时被覆盖，不会无限增长。

这个方法在com.gogo.travel.agent.service.AgentPipelineService#appendQueryRewritingShadowHistory这里被调用。

即自己"伪造"一条消息，保存在session中：

```
private void appendQueryRewritingShadowHistory(String sessionId, String originalQuestion) {
    if (originalQuestion == null || originalQuestion.isBlank()) {
        return;
    }
    Msg userMsg = Msg.builder()
            .role(MsgRole.USER)
            .name("user")
            .content(TextBlock.builder().text(originalQuestion).build())
            .build();

    JSONObject payload = new JSONObject();
    payload.put("related", false);
    payload.put("rewritten_question", originalQuestion);
    payload.put("reason", "L1/L2 快路径命中，本轮未触发改写");
    Msg assistantMsg = Msg.builder()
            .role(MsgRole.ASSISTANT)
            .name(QueryRewritingAgent.NAME)
            .content(TextBlock.builder().text(payload.toJSONString()).build())
            .build();

    sessionPersistenceHook.appendStatelessHistory(sessionId, QueryRewritingAgent.NAME, userMsg, assistantMsg);
}
Plain Text
```

在L1/L2命中时调用这个方法即可：

```
public Mono<Msg> executeFullPipeline(List<Msg> inputMessages, String sessionId, String userId) {
    String originalQuestion = extractLatestUserText(inputMessages);

    // 第一步：先用原始问题做 L1/L2 快速意图识别（不触发 L3 LLM）。
    return Mono.fromCallable(() -> intentRecognitionRouter.route(originalQuestion))
            .subscribeOn(Schedulers.boundedElastic())
            .flatMap(fastHit -> {
                if (fastHit.isPresent()) {
                    // L1/L2 命中：无需问题改写，直接进入后续调度。
                    String intentJson = JSON.toJSONString(fastHit.get().toJsonMap());
                    logger.info("[PIPELINE] L1/L2 命中，跳过问题改写，直接调度: {}", intentJson);
                    // 快路径绕过了 QueryRewritingAgent 的实际 call，需合成一条影子历史写回 Session，
                    // 以免下一轮未命中 L1/L2 时 QueryRewritingAgent 看不到本轮上下文、无法消除指代。
                    appendQueryRewritingShadowHistory(sessionId, originalQuestion);
                    conversationTitleService.updateTitleAsync(sessionId, userId, originalQuestion, intentJson);
                    return dispatchByIntent(intentJson, inputMessages, originalQuestion, sessionId, userId);
                }
                // L1/L2 未命中：先做问题改写，再重新走 L1/L2/L3 及后续流程。
                logger.info("[PIPELINE] L1/L2 未命中，进入问题改写后重新识别流程");
                return rewriteThenRecognizeAndDispatch(inputMessages, sessionId, userId);
            })
            .doFinally(signal -> executionRegistry.remove(sessionId))
            .contextWrite(Context.of("sessionId", sessionId, "userId", userId));
}
Plain Text
```

![](https://g.alicdn.com/aone-tb/thoughts-front/images/no-search-result.c0ec38f7.png)

你可以将零散的思绪与文字先整理为草稿

添加子内容

删除等操作

删除等操作
# ：更多大模型学习资源+V备用fee1024
