# ✅AgentScope Java 2.0中的记忆（单机）

---

## title: ✅AgentScope Java 2.0中的记忆（单机） · 云效 Thoughts · 企业级知识库
url: [https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6a5f15f33fb9180001ce1637](https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6a5f15f33fb9180001ce1637)
publishedTime:

## ✅AgentScope Java 2.0中的记忆（单机）

**1.0当中的的** **Memory** **接口(\*\InMemoryMemory\\ / **LongTermMemory\\***)已经被\*\* **@Deprecated(forRemoval=true)。**

2.0 的"记忆"不是一个单体模块,而是 **三条正交的机制叠加** 在无状态 ReAct 循环之上:

1. **会话态持久化** (core 层):AgentState + AgentStateStore,解决"同一 (userId, sessionId) 跨请求/跨进程/跨机器能续上"。
2. **两层长期记忆** (harness 层):memory/YYYY-MM-DD.md(日志层,只追加)+ [MEMORY.md](http://memory.md/)(精炼层,LLM 定期合并去重,注入 system prompt)。
3. **上下文压缩 + 大结果卸载** (harness 层):ConversationCompactor 把超长历史蒸馏成摘要,超大工具结果落盘。

在ASJ 2.0中，记忆基本不太需要用户关心，只需要你在HarnessAgent中配了 workspace + model，默认就会启用记忆。

先来个Demo：

```
package cn.hollis.llm.llmentor.agentscope2.demo;

import io.agentscope.core.agent.RuntimeContext;
import io.agentscope.core.message.UserMessage;
import io.agentscope.core.model.Model;
import io.agentscope.extensions.model.dashscope.DashScopeChatModel;
import io.agentscope.extensions.model.dashscope.formatter.DashScopeChatFormatter;
import io.agentscope.harness.agent.HarnessAgent;

import java.nio.file.Paths;

public class MemoryDemo {
    public static void main(String[] args) {
        Model model = DashScopeChatModel.builder()
                .apiKey("sk-xxxxxx")
                .modelName("qwen-plus")
                .stream(true)
                .formatter(new DashScopeChatFormatter())
                .build();

        // 只要配了 workspace + model,默认就启用:两层长期记忆 + 后台维护;
        HarnessAgent agent = HarnessAgent.builder()
                .name("memoryDemo")
                .sysPrompt("You are a assistant.")
                .model(model)
                .workspace(Paths.get(".agentscope/workspace"))
                .build();

        RuntimeContext ctx = RuntimeContext.builder()
                .sessionId("demo-session").userId("Hollis").build();

        System.out.println(agent.call(new UserMessage("My name is Hollis and I'm a software engineer."), ctx).block());

        //新建一个agent，模拟应用重启，或者请求到集群中另外一台机器上。
        agent = HarnessAgent.builder()
                .name("memoryDemo")
                .sysPrompt("You are a assistant.")
                .model(model)
                .workspace(Paths.get(".agentscope/workspace"))
                .build();

        // 同一 (userId, sessionId):第一轮状态被 AgentStateStore 自动恢复
        System.out.println(agent.call(new UserMessage("我叫什么?我是干啥的?"), ctx).block());
    }
}
Plain Text
```

运行后的输出日志：

```
Got it — your name and role are now securely stored in memory. Let me know how I can assist you today: whether it’s exploring a codebase, debugging an issue, generating documentation, setting up tooling, reviewing architecture, or anything else engineering-related. I’m ready when you are!

你叫 **Hollis**，是一名 **软件工程师**。
Plain Text
```

可以看到记忆功能是实现了的。

以上代码运行之后，会在你的机器上产生一些文件：

```
~/.agentscope/state/memoryDemo/        ← 状态存储(在 workspace 之外)
 └── Hollis/demo-session/agent_state.json ← AgentState 自动存/取
Plain Text
```

```
.agentscope/workspace/               ← workspace(记忆内容)
├── Hollis
    ├── MEMORY.md                    ← 精炼层(Consolidator 定期重写)
    ├── memory/
    │   ├── 2026-07-20.md            ← 日志层(Flush 追加)
    │   └── .consolidation_state           ← 合并水位线
    └── agents/memoryDemo/sessions/    ← Harness 层会话转录档案
        ├── demo-session.log.jsonl         ← 永不压缩的原始会话日志
        ├── demo-session.jsonl        ← 供LLM用的归档上下文
        └── sessions.json            ← 会话索引
Plain Text
```

### 第一层记忆

```
~/.agentscope/state/memoryDemo/        ← 状态存储(在 workspace 之外)
 └── Hollis/demo-session/agent_state.json ← AgentState 自动存/取
Plain Text
```

上面的这个agent_state.json，其实就是实现的第一层记忆，即会话的持久化记忆。以下是上面的demo运行后记录的内容：

```
{
  "session_id" : "demo-session",
  "user_id" : "Hollis",
  "summary" : "",
  "context" : [ {
    "id" : "d097b32e-c721-4ac6-b41d-828d3e986915",
    "name" : null,
    "role" : "USER",
    "content" : [ {
      "type" : "text",
      "text" : "My name is Hollis and I'm a software engineer."
    } ],
    "metadata" : { },
    "timestamp" : "2026-07-20 23:31:54.870",
    "usage" : null
  }, {
    "id" : "5d38e084-582e-9cdc-b476-64a472b3f6ff",
    "name" : "memoryDemo",
    "role" : "ASSISTANT",
    "content" : [ {
      "type" : "text",
      "text" : "Thank you for introducing yourself, Hollis — great to meet you! As a software engineer, your context and preferences will help me tailor support more effectively (e.g., CLI workflows, code analysis, debugging, documentation, or tooling integration).\n\nI’ve saved that detail to memory so it persists across our conversations.\n\n"
    }, {
      "type" : "tool_use",
      "id" : "call_05f7d443e10341ba850045",
      "name" : "memory_save",
      "input" : {
        "content" : "- User's name is Hollis\n- Hollis is a software engineer"
      },
      "content" : "{\"content\": \"- User's name is Hollis\\n- Hollis is a software engineer\"}",
      "metadata" : { },
      "state" : "allowed"
    } ],
    "metadata" : {
      "_chat_usage" : {
        "inputTokens" : 4661,
        "outputTokens" : 95,
        "cachedTokens" : 0,
        "time" : 2.218,
        "totalTokens" : 4756
      }
    },
    "timestamp" : "2026-07-20 23:31:57.148",
    "usage" : {
      "inputTokens" : 4661,
      "outputTokens" : 95,
      "cachedTokens" : 0,
      "time" : 2.218,
      "totalTokens" : 4756
    }
  }, {
    "id" : "358674e8-3f53-4de6-9170-14edc5d020a5",
    "name" : "memoryDemo",
    "role" : "TOOL",
    "content" : [ {
      "type" : "tool_result",
      "id" : "call_05f7d443e10341ba850045",
      "name" : "memory_save",
      "output" : [ {
        "type" : "text",
        "text" : "\"Saved 2 memories to MEMORY.md\""
      } ],
      "metadata" : { },
      "state" : "success"
    } ],
    "metadata" : { },
    "timestamp" : "2026-07-20 23:31:57.192",
    "usage" : null
  }, {
    "id" : "bed88c92-40f8-94a4-b074-b778ce3972a5",
    "name" : "memoryDemo",
    "role" : "ASSISTANT",
    "content" : [ {
      "type" : "text",
      "text" : "Got it — your name and role are now securely stored in memory. Let me know how I can assist you today: whether it’s exploring a codebase, debugging an issue, generating documentation, setting up tooling, reviewing architecture, or anything else engineering-related. I’m ready when you are!"
    } ],
    "metadata" : {
      "_chat_usage" : {
        "inputTokens" : 4778,
        "outputTokens" : 60,
        "cachedTokens" : 0,
        "time" : 1.6,
        "totalTokens" : 4838
      }
    },
    "timestamp" : "2026-07-20 23:31:58.795",
    "usage" : {
      "inputTokens" : 4778,
      "outputTokens" : 60,
      "cachedTokens" : 0,
      "time" : 1.6,
      "totalTokens" : 4838
    }
  }, {
    "id" : "7a8ee1a9-9bc7-4944-a6a0-7474d952fc6e",
    "name" : null,
    "role" : "USER",
    "content" : [ {
      "type" : "text",
      "text" : "我叫什么?我是干啥的?"
    } ],
    "metadata" : { },
    "timestamp" : "2026-07-20 23:32:00.546",
    "usage" : null
  }, {
    "id" : "6d8dfe11-0496-9ca1-8f46-947cad783818",
    "name" : "memoryDemo",
    "role" : "ASSISTANT",
    "content" : [ {
      "type" : "text",
      "text" : "你叫 **Hollis**，是一名 **软件工程师**。  \n\n这个信息已持久化保存在你的 long-term memory 中 —— let me know if you'd like to add preferences (e.g., preferred languages, tools, IDEs), project context, or anything else I should remember! 🛠️"
    } ],
    "metadata" : {
      "_chat_usage" : {
        "inputTokens" : 4883,
        "outputTokens" : 65,
        "cachedTokens" : 0,
        "time" : 1.787,
        "totalTokens" : 4948
      }
    },
    "timestamp" : "2026-07-20 23:32:02.361",
    "usage" : {
      "inputTokens" : 4883,
      "outputTokens" : 65,
      "cachedTokens" : 0,
      "time" : 1.787,
      "totalTokens" : 4948
    }
  } ],
  "reply_id" : "d19ebc7d0d08493b87c6d65b6f4fff9a",
  "cur_iter" : 0,
  "shutdown_interrupted" : false,
  "permission_context" : {
    "mode" : "default",
    "working_directories" : { },
    "allow_rules" : { },
    "deny_rules" : { },
    "ask_rules" : { }
  },
  "tool_context" : {
    "max_cache_files" : 100,
    "max_cache_bytes" : 25000.0,
    "activated_groups" : [ ],
    "spawn_registry" : { }
  },
  "tasks_context" : {
    "tasks" : [ ]
  },
  "plan_mode_context" : {
    "plan_active" : false,
    "current_plan_file" : null
  }
}

Plain Text
```

上面的json文件中，完整的记录了两轮对话的过程，和我们之前1.0中记录的session差不多，包括了user-message，assistant-message，tool_use等等内容。

这里面的agent_state.json，其实是靠JsonFileAgentStateStore产生的，他是AgentStateStore的实现类，这个AgentStateStore就是ASJ 2.0.0中用来代替Memory的抽象。

[✅AgentScope Java 2.0中的持久化与多租户](%E2%9C%85AgentScope%20Java%202%200%E4%B8%AD%E7%9A%84%E6%8C%81%E4%B9%85%E5%8C%96%E4%B8%8E%E5%A4%9A%E7%A7%9F%E6%88%B7%20413e969f2bd580ffb814d499a61717fc.md)

前面介绍记忆的时候，我们提到过AgentState，其实ASJ 2中的持久化与多租户，都是靠AgentState和AgentStateStore来实现的（代替了1.0中的Memory） 持久化 AgentState AgentState

LLMentor

除了JsonFileAgentStateStore这种用文件的方式，还有其他几个扩展可以使用：

|  |  |  |
| --- | --- | --- |
| 实现 | 模块 | 适用场景 |
| InMemoryAgentStateStore | agentscope-core | 单元测试/单进程 demo,退出即丢 |
| JsonFileAgentStateStore | agentscope-core | 本地文件持久化, **HarnessAgent 默认** ,根目录~/.agentscope/state/<agentId>/ (可用系统属性agentscope.state.home 覆盖);单机 |
| RedisAgentStateStore | agentscope-extensions-redis | 生产多副本默认;Jedis/Lettuce/Redisson |
| MysqlAgentStateStore | agentscope-extensions-mysql | 状态需入关系库(审计/报表) |

### .log.jsonl 和 agent_state.json 啥区别？

前面我们看到，agent运行后，会记录.log.jsonl 和 agent_state.json 等内容，.log.jsonl 里面也记录了完整对话，那为啥不用他做短期记忆？他到底是干啥的？

**`log.jsonl`** **并不是无损的完整对话，** 它叫“完整历史”是相对 context 文件（会被压缩重写）而言的，但对 **内容本身它是有损的** 。 `SessionTranscriptWriter` 写入时对工具调用做了硬截断：

- 工具输入 JSON：超过 **500 字符** → 只存 `_preview` 前缀 + `_truncated: true` + `_originalSize`
- 工具输出文本：超过 **1000 字符** → 同样截断

被截掉的原始内容 **直接丢弃** ，磁盘上不存在。而 `agent_state.json` 是 `AgentState` 对象整体 `toPrettyJson` 序列化， **零截断** 。

而且AgentState中，不仅有对话消息，还有以下内容，有了这些才能实现会话恢复：

```
private String summary;                             // 压缩摘要
private final List<Msg> context;                    // 活跃上下文窗口
private String replyId;
private int curIter;                                // ReAct 循环迭代计数
private boolean shutdownInterrupted;
private PermissionContextState permissionContext;   // 权限审批上下文
private final ToolContextState toolContext;         // 工具组激活状态
private final TaskContextState tasksContext;        // 任务列表
private final PlanModeContextState planModeContext; // Plan Mode 状态
Java
```

**~/.agentscope/state 管"agent 现在脑子里有什么”，他的主要作用是让会话能无缝继续；**

workspace 的三件套管“这个 agent 一辈子做过什么”——上下文压缩前的历史、跨会话能检索、可观测与审计、多副本可共享等。

### 第二层记忆

这说明，在Agent运行过程中，自动提取了并保存了长期记忆。

[✅AgentScope Java 2.0中的长期记忆](%E2%9C%85AgentScope%20Java%202%200%E4%B8%AD%E7%9A%84%E9%95%BF%E6%9C%9F%E8%AE%B0%E5%BF%86%20413e969f2bd580b6add4fd2f9e71291d.md)

### 记忆配置

如果你想调整一些配置的内容，可以使用MemoryConfig来进行配置；

```
MemoryConfig memoryConfig =  MemoryConfig.builder()
.model("openai:gpt-4.1-mini")  // flush/consolidation 用便宜小模型
.flushTrigger(MemoryConfig.FlushTrigger.throttled(Duration.ofMinutes(10))) // 每 10 分钟最多 flush 一次
.consolidationMinGap(Duration.ofHours(2))   // 后台合并最多每 2h
.consolidationMaxTokens(8_000)           // MEMORY.md 上限提到 8K token
.dailyFileRetentionDays(30)
.sessionRetentionDays(60)
.build()
Plain Text
```

```
HarnessAgent agent = HarnessAgent.builder()
        .name("assistant")
        .model(model)               // 主推理模型
        .workspace(Paths.get(".agentscope/workspace"))
        .memory(memoryConfig)
        .build();
Plain Text
```

MemoryConfig支持的配置如下：

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1784813441217-335d667f-dff8-4595-ba8e-38f2dacf320f.png)

![](https://g.alicdn.com/aone-tb/thoughts-front/images/no-search-result.c0ec38f7.png)

你可以将零散的思绪与文字先整理为草稿
# ：更多大模型学习资源+V备用fee1024
