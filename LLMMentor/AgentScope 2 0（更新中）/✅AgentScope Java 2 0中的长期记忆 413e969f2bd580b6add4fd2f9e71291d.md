# ✅AgentScope Java 2.0中的长期记忆

---

## title: ✅AgentScope Java 2.0中的长期记忆 · 云效 Thoughts · 企业级知识库
url: [https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6a855079a7c8ff000134f6dc](https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6a855079a7c8ff000134f6dc)
publishedTime:

## ✅AgentScope Java 2.0中的长期记忆

在ASJ 1.0中，长期记忆是靠外部能力支持的，比如直接用百炼、mem0的长期记忆的能力。在ASJ 2.0中，改了一种新的方式，采用内置开箱即用的方式，将长期记忆与工作区文件统一管理。

这个长期记忆保存在这里：

```
.agentscope/workspace/               ← workspace(记忆内容)
├── Hollis
    ├── MEMORY.md                    ← 精炼层(Consolidator 定期重写)
    ├── memory/
    │   ├── 2026-07-20.md            ← 日志层(Flush 追加)
    │   └── .consolidation_state           ← 合并水位线
    └── agents/memoryDemo/sessions/
        ├── demo-session.log.jsonl         ← 永不压缩的原始会话日志
        ├── demo-session.jsonl
        └── sessions.json
Plain Text
```

这里可以看到其实还是分了两层：

- **Layer 1 · 精炼层** [MEMORY.md](http://memory.md/)：LLM 定期合并、去重、限长后整体重写。 **只由** **MemoryConsolidator** **写**,且是唯一被注入 system prompt 的一层。

```
\`\`\`markdown
- User's name is Hollis
- Hollis is a software engineer
\`\`\`
~
Plain Text
```

- **Layer 2 · 日志层** memory/YYYY-MM-DD.md：只追加、不去重,每次 flush 追加一个带时间戳的小节。 **只由** **MemoryFlushManager** **写** 。

```
## Memory Flush — 2026-10-15T11:05:15.894872Z
- Hollis is a software engineer.
- Hollis’s local workspace path is \`/Users/hollis/workspace/mentor_push/LLMentorPush\`.

## Memory Flush — 2026-10-15T11:22:01.259437Z
- Hollis confirmed their name and role as a software engineer twice in this session, reinforcing identity for persistent memory.
- Hollis has expressed openness to documenting preferences (e.g., editor, language stack, workflow habits) for future reference.
~
Plain Text
```

可以看到，这其实就是用户画像相关的东西了，也就是我们前面讲过的长期记忆。

### 三次 LLM 调用

前面讲的这个过程，会额外产生 **三次相互独立的 LLM 调用**:

|  |  |  |  |  |
| --- | --- | --- | --- | --- |
| # | 操作 | 写到哪 | 默认提示词 | 自定义 |
| 1 | **Flush** — 从对话窗口提取长期事实 | `memory/YYYY-MM-DD.md` （追加） | `MemoryFlushManager.DEFAULT_FLUSH_PROMPT` | `MemoryConfig.builder().flushPrompt(...)` |
| 2 | **Consolidation** — 合并日记账 | `MEMORY.md` （整体重写） | `MemoryConsolidator.DEFAULT_CONSOLIDATION_PROMPT` | `MemoryConfig.builder().consolidationPrompt(...)` |
| 3 | **Compaction** — 压缩对话前缀为一条摘要 | 注入当前上下文 | `CompactionConfig.DEFAULT_SUMMARY_PROMPT` | `CompactionConfig.builder().summaryPrompt(...)` |

前两个是"长期记忆沉淀"（ `MemoryConfig` 管），第三个是"上下文压缩"（ `CompactionConfig` 管）。 三者默认共用 Agent 主模型，但 `MemoryConfig` / `CompactionConfig` 均支持 `.model(...)` 换成轻量模型省钱。

Flush 的三个触发点

1. 每次 `call()` 结束（默认 `FlushTrigger.always()` ，可改 `never()` / `throttled(Duration)` ）；
2. **压缩前提取** ： `CompactionConfig.flushBeforeCompact=true` （默认），压缩前先把前缀刷入日记账；
3. **溢出安全网** ：模型返回 `context_length_exceeded` 时强制压缩并重试（含 flush）——仅在配置了 `compaction(...)` 时生效。

Flush 与 offload 均 **异步** 执行（响应流 `doOnComplete` 后 fire-and-forget），不阻塞 `call()` 返回。

**MemoryConfig（长期记忆沉淀）：**

|  |  |  |
| --- | --- | --- |
| 字段 | 默认 | 说明 |
| `model` | null（用主模型） | flush/consolidation 专用模型，可为 `"provider:model"` 串 |
| `flushPrompt` | DEFAULT_FLUSH_PROMPT | 提取事实的 SYSTEM 提示词 |
| `consolidationPrompt` | DEFAULT_CONSOLIDATION_PROMPT | 合并模板（必须含恰好两个 `%d` ：token 上限、字符上限，Builder 构造期校验） |
| `consolidationMaxTokens` | 4000 | [MEMORY.md](http://memory.md/) token 上限 |
| `consolidationMinGap` | 30 min | 后台合并最小间隔（首次立即执行） |
| `dailyFileRetentionDays` | 90 | 日记账归档到 `memory/archive/` 的天数 |
| `sessionRetentionDays` | 180 | 会话 JSONL 保留天数 |
| `flushTrigger` | `always()` | `ALWAYS` / `NEVER` / `THROTTLED(Duration)` |

**CompactionConfig（上下文压缩）：**

|  |  |  |
| --- | --- | --- |
| 字段 | 默认 | 说明 |
| `triggerMessages` | 50 | 按消息数触发（0=关） |
| `triggerTokens` | 0 | 按 token 触发；0=动态（模型窗口 - reserved） |
| `keepMessages` | 20 | 压缩后保留的尾部消息数 |
| `keepTokens` | \-1 | \-1=动态；0=用 keepMessages；>0=固定 token 预算 |
| `flushBeforeCompact` | true | 压缩前先 flush |
| `offloadBeforeCompact` | true | 压缩前把原始消息落 `*.log.jsonl` |
| `summaryPrompt` | DEFAULT_SUMMARY_PROMPT | 必须含 `{messages}` 占位符 |
| `truncateArgs` | 关 | 非 LLM 的工具参数截断（ `maxArgLength` ），先截后压缩省 token |

记忆文件写在由 `RuntimeContext` 根据scope确定：

|  |  |  |
| --- | --- | --- |
| Scope | 命名空间前缀 | 说明 |
| `USER` （默认） | `userId` ；缺失时回退 `sessionId` | 同一用户的所有会话共享记忆 |
| `SESSION` | `sessionId` | 每会话独立记忆 |
| `AGENT` | 无（工作区本身按 Agent 隔离） | 同一 Agent 全局共享 |
| `GLOBAL` | 无 | 同一 store 全局共享（慎用） |

即： `RuntimeContext.builder().userId("alice").sessionId("s1").build()` 时， 记忆文件位于 `<workspace>/alice/memory/` 与 `<workspace>/alice/MEMORY.md` 。

## 实现原理

三个组件、两条写入路径、一条读取路径

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1791462442132-f9d5cef2-a8dd-4030-83cc-a0046d5b2c51.png)

|  |  |  |  |
| --- | --- | --- | --- |
| 文件 | 写入者 | 读取者 | 写方式 |
| `memory/YYYY-MM-DD.md` | MemoryFlushManager、MemorySaveTool、MemoryMaintenanceMiddleware（归档移动） | FlushManager（去重上下文）、Consolidator、memory工具 | **只追加** |
| `MEMORY.md` | **仅** MemoryConsolidator（整体重写）、MemorySaveTool（追加） | WorkspaceContextMiddleware（注入）、FlushManager（去重上下文）、memory 工具 | **整体重写** （consolidation） |
| `memory/.consolidation_state` | MemoryConsolidator | MemoryConsolidator | 水位线时间戳 |
| `sessions/*.log.jsonl` | TranscriptMiddleware（压缩 offload） | session_search | 只追加、永不压缩 |

## 提取（Flush）：从对话中沉淀事实

### 触发点：响应流完成后

MemoryFlushMiddleware.java：

```
public Flux<AgentEvent> onAgent(Agent agent, RuntimeContext ctx, AgentInput input,
        Function<AgentInput, Flux<AgentEvent>> next) {
    final RuntimeContext rc = ctx != null ? ctx : RuntimeContext.empty();
    return next.apply(input).doOnComplete(() -> scheduleFlush(agent, rc));
}
Plain Text
```

挂在 `onAgent` 的 `doOnComplete` 上—— **用户先拿到完整响应，提取在后台跑** ，不阻塞本轮回复。提取窗口是 **执行时刻** 的 `AgentState.getContext()` 全量消息（ `doFlush` 里 `RuntimeContext.resolveAgentState(rc, agent)` ），而不是调度时刻的快照——这是排队能安全合并的前提。

### LLM 提取：带着“已有记忆”做增量去重

MemoryFlushManager.flushMemories 的输入构造很讲究：

1. **序列化对话** （ `serializeMessages` ）：剔除 `SYSTEM` 角色与内部上下文消息（含 `<session_context>` 的消息、compaction 摘要消息）；工具调用渲染成 `[tool_call: name(参数JSON≤500字符)]` 、工具结果 `[tool_result: name] 文本≤1000字符` ——让模型能从工具交互中提取事实，又控制 token；
2. **拼 user prompt** ：现有 `MEMORY.md` （标注 *"read-only... do NOT restate"* ）+ 今日日记账已有内容（ *"your output will be appended after"* ）+ 对话文本。 **即提取模型能看见全部已知记忆，只输出增量** ；
3. SYSTEM 用 `DEFAULT_FLUSH_PROMPT` ：要求输出 markdown bullet list、每条自包含可独立检索、没东西可记时输出精确的 `NO_REPLY` ；
4. `model.stream()` 流式收集文本，空白或 `NO_REPLY` 直接跳过。
5. 拿到LLM调用结果之后，调用writeMemoryFiles把记忆写到文件中。

### 落盘：只写日记账，不碰 [MEMORY.md](http://memory.md/)

```
// writeMemoryFiles (L225-235)
String dailyEntry = String.format("\n## Memory Flush — %s\n%s\n",
        Instant.now(), content);                     // 带时间戳的段落标题
workspaceManager.appendUtf8WorkspaceRelative(rc,
        "memory/" + LocalDate.now() + ".md", dailyEntry);
Plain Text
```

追加写（原子性由 WorkspaceManager 保证），路径经命名空间解析后实际是 `<workspace>/<userId>/memory/2026-10-08.md` 。失败仅 `log.warn` ，不影响主流程。

默认的提取提示词：

```
"""
You are a memory extraction assistant. Analyze the conversation below and extract \
important facts, decisions, preferences, and contextual information that should be \
remembered for future conversations.

Output ONLY the extracted memories as a markdown bullet list. Each item should be \
a concise, self-contained fact. Include dates, names, and specifics when available.

If there is nothing worth remembering, respond with exactly: NO_REPLY

Guidelines:
- Extract user preferences, personal information, project decisions
- Capture important technical decisions and their rationale
- Note any commitments, deadlines, or action items
- Record relationship context (who works on what, team structure)
- Ignore routine greetings, tool invocations, and ephemeral status updates

IMPORTANT — write target and append-only rules:
- You are writing to TODAY'S daily memory ledger (memory/YYYY-MM-DD.md), NOT to \
MEMORY.md. The daily ledger is append-only — your output will be appended after the \
entries already shown below.
- MEMORY.md is the curated long-term memory and is shown ONLY as read-only context. \
Do NOT restate facts already covered by MEMORY.md or by today's earlier entries; a \
separate consolidation step periodically merges new daily entries into MEMORY.md.
- Keep each bullet point independent and self-contained so entries can be searched \
individually.\
""";
Plain Text
```

## 加载：[MEMORY.md](http://memory.md/) 如何进入模型上下文

### 注入点：WorkspaceContextMiddleware

WorkspaceContextMiddleware（同样是 `HarnessRuntimeMiddleware` ）在 **每次调用构建系统上下文时** 执行 `buildWorkspaceSection` ：

```
boolean includeMemoryContext = includeMemoryContext();   // !(disableMemoryTools && disableMemoryHooks)
String memoryContent = includeMemoryContext
        ? workspaceManager.readMemoryMd(rc).strip()      // 读 <ns>/MEMORY.md
        : "";
Plain Text
```

读取走 `readWithOverride` **两层模式** ：远端 filesystem 优先（沙箱/分布式场景），本地磁盘回退。 `MEMORY.md` 不存在时得到空串——仍会生成空标签 `<memory_context></memory_context>` ，不报错。

### Token 预算与截断

记忆不是无脑全量注入：

```
int fixedTokens = estimateTokens(sessionContext) + agents + knowledge + additional;
int available = maxContextTokens - fixedTokens;      // 默认总预算 8000 token
if (available > 0 && memoryTokens > available) {
    memoryContent = truncateToTokenBudget(memoryContent, available);  // 4 chars ≈ 1 token
}
Plain Text
```

截断后尾部追加提示：

- 工具可用时： `"... (memory truncated — use memory_search for older entries) ..."` ——这正是模型看到“MEMORY truncated”后主动调 `memory_search` 深挖的机制来源；
- 工具被禁用时退化为普通 `"... (memory truncated) ..."` 。

### 最终形态

`buildLoadedContextSection` 把各上下文包进 XML 标签：

```
<loaded_context>  <agents_context>...</agents_context>  <memory_context>    - User prefers homestays when traveling    - ...  </memory_context>  <domain_knowledge_context>...</domain_knowledge_context></loaded_context>
Plain Text
```

旁边还注入 `MEMORY_RECALL_GUIDANCE` / `MEMORY_PERSISTENCE_GUIDANCE` （教模型何时调 `memory_search` / `memory_save` ）。由于上下文每 call 重建，consolidation 刚重写的 [MEMORY.md](http://memory.md/) **下一轮对话立即生效** 。

### Agent 主动写：memory_save 的双写设计

MemorySaveTool（用户明确说“记住 X”时 LLM 调用）：

```
workspaceManager.appendUtf8WorkspaceRelative(rc, MEMORY_MD, section);   // ① 直接进 MEMORY.md — 立即生效
workspaceManager.appendUtf8WorkspaceRelative(rc, dailyPath,             // ② 同时记入日记账
        "\n## Memory Save — " + Instant.now() + "\n" + content + "\n");
Plain Text
```

## 缺点

通过前面的介绍，大家知道了他的长期记忆的实现方式，其实如果了解过其他的长期记忆的方案，或者是前面我们讲的其他的长期记忆的东西仔细学了的话，就能发现，ASJ 2中内置的这个长期记忆也有不好的地方。

ASJ 2.0中注入的 [MEMORY.md](http://memory.md/) 是整体内容，与当前用户问题无关——不管你问天气还是问项目进度，注入的都是同一份精选记忆。筛选只发生在写入侧（提取+合并）和容量侧（截断），不存在“根据当前 query 挑相关记忆”这一步。

那么也就意味着，记忆如果多的了话，就会出现占用上下文，无关信息影响最终答案等问题。

[✅AgentScope Java 2.0中的长期记忆](%E2%9C%85AgentScope%20Java%202%200%E4%B8%AD%E7%9A%84%E9%95%BF%E6%9C%9F%E8%AE%B0%E5%BF%86%20413e969f2bd580b6add4fd2f9e71291d.md)

[落盘：只写日记账，不碰 MEMORY.md](%E2%9C%85AgentScope%20Java%202%200%E4%B8%AD%E7%9A%84%E9%95%BF%E6%9C%9F%E8%AE%B0%E5%BF%86%20413e969f2bd580b6add4fd2f9e71291d.md)

[加载：MEMORY.md 如何进入模型上下文](%E2%9C%85AgentScope%20Java%202%200%E4%B8%AD%E7%9A%84%E9%95%BF%E6%9C%9F%E8%AE%B0%E5%BF%86%20413e969f2bd580b6add4fd2f9e71291d.md)

[缺点](%E2%9C%85AgentScope%20Java%202%200%E4%B8%AD%E7%9A%84%E9%95%BF%E6%9C%9F%E8%AE%B0%E5%BF%86%20413e969f2bd580b6add4fd2f9e71291d.md)

![](https://g.alicdn.com/aone-tb/thoughts-front/images/no-search-result.c0ec38f7.png)

你可以将零散的思绪与文字先整理为草稿

添加子内容
# ：更多大模型学习资源+V备用fee1024
