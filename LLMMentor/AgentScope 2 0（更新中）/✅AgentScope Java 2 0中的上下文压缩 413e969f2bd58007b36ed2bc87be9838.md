# ✅AgentScope Java 2.0中的上下文压缩

---

## title: ✅AgentScope Java 2.0中的上下文压缩 · 云效 Thoughts · 企业级知识库
url: [https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6a61c28d74e4030001eb8600](https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6a61c28d74e4030001eb8600)
publishedTime:

## ✅AgentScope Java 2.0中的上下文压缩

前面介绍了说ASJ 2中把Memory给干掉了，但是我们介绍ASJ 1.0的时候，说过一个上下文自动压缩，他也是基于Memory机制扩展的。那么2.0中又是则呢么做的呢？

2.0 里这套机制部以 middleware 形式插到 onReasoning 钩子上,自动运行、可独立开关:

|  |  |  |
| --- | --- | --- |
| 策略 | 处理的问题维度 | 实现 |
| **对话摘要压缩** | context 的 **深度** (消息条数/累计 token 太多) | CompactionMiddleware + ConversationCompactor |
| **大工具结果卸载** | context 的 **宽度** (单条 TOOL 消息太大) | ToolResultEvictionMiddleware |
| **上下文溢出兜底** | 模型端仍抛 context_length_exceeded | HarnessAgent.recoverFromOverflow+forceCompactAndRetry |

3条策略默认全开、也可以单独关闭。

### 对话摘要压缩

CompactionMiddleware 实现了 HarnessRuntimeMiddleware，挂接在 ReActAgent 的 onReasoning 钩子点，所以每次模型推理前都会先跑一遍压缩检查。

它的工作步骤是：先把 ReasoningInput.messages() 里的 SYSTEM 消息拆出来，剩余的非 SYSTEM 消息交给 ConversationCompactor.compactIfNeeded；如果触发了压缩，就把结果写回 AgentState.contextMutable()，再把 SYSTEM 消息拼回去构造新的 ReasoningInput 传给下游。

```
public Flux<AgentEvent> onReasoning(Agent agent, RuntimeContext ctx,
                                     ReasoningInput input,
                                     Function<ReasoningInput, Flux<AgentEvent>> next) {
    // ① 拆 system 与 conversation
    Msg systemMsg  = /* messages[0] if SYSTEM */;
    List<Msg> conv = /* rest */;

    // ② 动态阈值展开
    CompactionConfig eff = resolveEffectiveConfig();

    // ③ 交给 ConversationCompactor
    return compactor.compactIfNeeded(ctx, conv, eff, agentId, sessionId)
            .flatMapMany(opt -> {
                if (opt.isPresent()) {
                    // ④ 就地覆写 AgentState.contextMutable()
                    applyToContext(state, opt.get());
                    // ⑤ 构造新 ReasoningInput
                    List<Msg> newMsgs = withSystem(systemMsg, opt.get());
                    return next.apply(new ReasoningInput(newMsgs,
                                                        input.tools(),
                                                        input.options()));
                }
                return next.apply(input);         // ⑥ 未压缩透传
            })
            .onErrorResume(e -> next.apply(input)); // ⑦ 任何异常降级
}
Plain Text
```

核心压缩算法在ConversationCompactor中，执行流程如下

**第一步，先做两层轻量级非 LLM 预处理。** 先执行 truncateArgs 截断旧消息里 ToolUseBlock 的大字符串参数，再执行 pruneToolResults 对旧工具结果做 head+tail 裁剪。这两步只改“保留窗口之外”的旧消息，近期消息不动。

```
// Step 1a: Lightweight arg truncation (non-LLM).
// Step 1b: Aggregate tool-result pruning (non-LLM).
List<Msg> messages =
        pruneToolResults(
                truncateArgs(conversationMessages, config.getTruncateArgsConfig()),
                config.getPruneConfig());

Plain Text
```

pruneToolResults的核心执行逻辑：

1. 取出需要处理的原始 `ToolResultBlock` 的完整文本；
2. 调用 `buildPrunePreview(text, maxChars)` 生成截断后的预览（通常保留头部若干字符 + 省略提示）；
3. 用预览文本构建一个新的 `ToolResultBlock` ，保留原有的 `id` 和 `name` ，但 `output` 替换为仅含预览的 `TextBlock` ；
4. 用新 Block 替换原位置，再用新消息对象替换原消息对象（保持其他字段如 `metadata` 、 `timestamp` 不变）。

`buildPrunePreview` 是一个 **“掐头去尾”式文本截断工具** ，用于生成被裁剪工具结果的预览。

1. **平分预算** ：将 `maxChars` 对半分，头部和尾部各占一半。
2. **取头** ：从开头截取 `half` 个字符。
3. **取尾** ：从末尾截取 `half` 个字符（防止与头部重叠）。
4. **拼接** ：如果确实有内容被移除，返回 `头部 + "\n\n...(N chars pruned)...\n\n" + 尾部` ；否则原样返回。

头部通常有 JSON/XML 的起始标记、状态码等；尾部可能有结束标记或最后几条记录。 **丢弃中间冗余的** 长列表、大段日志，这部分内容往往价值最低。通过省略提示让模型知道内容已被截断，避免误以为这是完整结果。

**第二步，检查触发条件。** 触发可以是消息数（triggerMessages）或估算 token 数（triggerTokens）。

> 默认Builder 里 triggerMessages=50、triggerTokens=0，后者表示动态模式：实际阈值由 model.getContextWindowSize() - reserved 计算，reserved 默认 20k。如果模型没上报 context window，则回退到 160k（CompactionConfig.FALLBACK_TRIGGER_TOKENS）。
> 

Token 估算由 TokenCounterUtil 完成，采用字符比例法：每个 token 约 2.5 个字符，并为消息结构、tool call、tool result 加上固定开销。这是一个工程估算，不是精确 tokenizer。

```
int totalTokens = TokenCounterUtil.calculateToken(messages);
if (!shouldCompact(messages, totalTokens, config)) {
    return Mono.just(Optional.empty());
}
Plain Text
```

**第三步，确定 cutoff。** 这部分设计了一个安全的上下文截断点计算逻辑，用于决定从哪条消息开始丢弃旧内容。

determineCutoffIndex 决定从哪里把对话切成“前缀（待摘要）”和“尾部（保留原文）”。它支持按消息数保留（keepMessages）或按 token 预算保留（keepTokens）。

> 默认是动态模式：keepTokens=-1，有效值为 min(8k, max(2k, (contextWindow - reserved) \* 0.25))。cutoff 还会被 findSafeCutoffPoint 调整，确保不会把 ASSISTANT 的 tool-call 和对应的 TOOL result 拆开。
> 

```
int cutoff = determineCutoffIndex(messages, totalTokens, config);
if (cutoff <= 0) {
    log.debug("Compaction triggered but safe cutoff is 0 — skipping");
    return Mono.just(Optional.empty());
}
Plain Text
```

**第四步，长期记忆 flush 与消息 offload（可选）。** 这个步骤是上下文压缩前的 **两个可选前置步骤** ，都在 `determineCutoffIndex` 计算截断点之前执行，属于"先清理、再压缩"的准备阶段。

**4.1刷新长期记忆**

```
if (config.isFlushBeforeCompact()) {
    flushManager.flushMemories(rc, prefix)
        .doOnSuccess(...)
        .onErrorResume(...)
}
Plain Text
```

- **作用** ：把前缀消息中的长期记忆（如用户画像、历史摘要）刷入持久化存储，避免压缩时丢失。
- **容错** ：失败只打警告日志，返回 `Mono.empty()` ，不影响后续流程—— **best-effort** 策略。

**4.2** **卸载原始消息到 JSONL（offloadMessages）**

```
if (config.isOffloadBeforeCompact()) {
    Mono.fromCallable(() -> {
        flushManager.offloadMessages(rc, messages, agentId, sessionId);
        return flushManager.resolveOffloadPath(rc, agentId, sessionId);
    })
    .doOnSuccess(...)
    .onErrorResume(...)
}
Plain Text
```

- **作用** ：把原始消息列表序列化到 JSONL 文件并返回文件路径，相当于"把完整对话存档"。这样压缩后即使丢弃了旧消息，后续需要时还能从磁盘回溯。
- **容错** ：失败返回空字符串 `""` ，后续生成摘要消息时检测到路径为空就退化为简单格式（不带文件引用）。

**第五步，LLM 摘要。** 整个上下文压缩流程的 **最终组装阶段** ，把前面所有步骤串联起来，生成压缩后的消息列表。

```
return flushStep
        //串行执行前置步骤
        .then(offloadStep)
        .flatMap(
                offloadPath ->
                        summarizePrefix(prefix, config)
                                .map(
                                        summary -> {
                                            String filePath =
                                                    offloadPath.isBlank()
                                                            ? null
                                                            : offloadPath;
                                            Msg summaryMsg =
                                                    buildSummaryMessage(summary, filePath);
                                            List<Msg> compacted = new ArrayList<>();
                                            compacted.add(summaryMsg);
                                            compacted.addAll(tail);
                                            log.info(
                                                    "Compaction complete: {} msgs → 1"
                                                            + " summary + {} tail = {}"
                                                            + " total",
                                                    messages.size(),
                                                    tail.size(),
                                                    compacted.size());
                                            return Optional.of(compacted);
                                        }));
Plain Text
```

`summarizePrefix` 是比较核心的操作，即对前缀消息生成摘要文本。核心步骤：

```
//格式化 + 填 Prompt
String formatted = formatMessagesForSummary(prefix);
String prompt = config.getSummaryPrompt().replace("{messages}", formatted);

//构造一次独立 LLM 调用
List.of(Msg.builder().role(USER).content(TextBlock.text(prompt)).build())

//流式拼接响应
model.stream(...).reduce(new StringBuilder(), ...)
Plain Text
```

压缩默认的系统提示词（我翻译了一下）：

```
<role>
上下文提取助手
</role>

<primary_objective>
你在此任务中的唯一目标是从下方的对话历史中提取出质量最高、最相关的上下文信息。
</primary_objective>

<objective_information>
你即将达到可接受的输入 Token 总数上限，因此必须从对话历史中提取出质量最高、最相关的信息片段。
随后，你提取的上下文将覆盖下方展示的对话历史。正因如此，请确保你提取的上下文仅包含对继续推进整体目标而言最重要的信息。
</objective_information>

<instructions>
下方的对话历史将被你在此步骤中提取的上下文所替换。你需要确保不会重复执行已经完成的动作，因此从对话历史中提取的上下文应聚焦于对整体目标最重要的信息。

请使用以下章节来组织你的摘要（每个章节都要填写，若无内容则写“None”）：

## SESSION INTENT（会话意图）
用户的主要目标或请求是什么？

## SUMMARY（摘要）
最重要的上下文、决策、推理过程以及被否决的选项。

## ARTIFACTS（产出物）
已创建、修改或访问过的文件或资源（需注明具体路径和变更内容）。

## NEXT STEPS（后续步骤）
为实现会话意图仍需完成的具体任务。
</instructions>

请仔细阅读下方的完整对话历史，并提取最重要的上下文信息。仅回复你提取的上下文内容。

<messages>
{messages}
</messages>

Plain Text
```

**第六步，重建消息列表。**

```
Msg summaryMsg =
        buildSummaryMessage(summary, filePath);
List<Msg> compacted = new ArrayList<>();
compacted.add(summaryMsg);
compacted.addAll(tail);
log.info(
        "Compaction complete: {} msgs → 1"
                + " summary + {} tail = {}"
                + " total",
        messages.size(),
        tail.size(),
        compacted.size());
return Optional.of(compacted);
Plain Text
```

`buildSummaryMessage` 负责把 **摘要文本 + 可选的 offload 文件路径** 组装成一条正式插入上下文的 `Msg` ，属于上下文压缩的最后一步。

1. **有 offload 文件路径时** ：生成一段“你正处于被压缩过的对话中”的提示，告诉模型：
2. 完整历史已保存到 `filePath` ；
3. 后面 `<summary>...</summary>` 里是浓缩后的对话摘要。
4. **没有 offload 路径时** ：只保留一句简单说明： `"Here is a summary of the conversation to date:"` + 摘要文本。
5. **封装成消息** ：
6. `role` 固定为 `USER` ；
7. `name` 使用 `SUMMARY_MSG_NAME` ，方便后续识别这是一条“系统生成的摘要消息”；
8. `content` 是一个 `TextBlock` ，承载上面的提示文本；
9. `id` 通过 `buildSummaryMessageId(content)` 生成，避免和普通用户消息混淆。

### 大工具结果卸载

ToolResultEvictionMiddleware 与摘要压缩独立运行，专门处理“单条消息太宽”。

它在 onReasoning 时扫描 ToolResultBlock，如果文本长度超过 maxResultChars（默认 80k 字符，约 20k tokens），就把全文写到 {evictionPath}/{agentName}/{toolCallId}-{hash}，同时在上下文里替换为一个 placeholder，包含首尾各 previewChars（默认 2k）字符以及 read_file 路径提示。

默认排除 read_file、write_file、edit_file、grep_files、glob_files、list_files、memory_search、memory_get、session_search，但 **不排除** execute，因为 shell 输出可能非常大。

### 上下文溢出兜底

HarnessAgent 在 call() 异常路径上注册了 onErrorResume。

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1787151858347-0533e674-e6e8-45f7-b394-1d7fd8b3ede2.png)

当错误信息匹配 context_length_exceeded、maximum context、token limit 等关键字时，会调用 forceCompactAndRetry。

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1787151858344-8e3a127a-fc1d-403e-a709-1e571e390f26.png)

这里会构造一个 triggerMessages=1 的极端配置，强制压缩到只剩 1 条摘要消息，然后让底层 delegate 重新 call 一次。这个兜底只有在 builder 里没禁用 compaction 时才生效。

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1787151858398-9846ee81-6241-4717-bfd3-7376378301b5.png)

![](https://g.alicdn.com/aone-tb/thoughts-front/images/no-search-result.c0ec38f7.png)

你可以将零散的思绪与文字先整理为草稿

添加子内容
# ：更多大模型学习资源+V备用fee1024
