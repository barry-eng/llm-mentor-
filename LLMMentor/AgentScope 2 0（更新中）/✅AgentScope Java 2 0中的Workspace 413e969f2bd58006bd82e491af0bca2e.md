# ✅AgentScope Java 2.0中的Workspace

---

## title: ✅AgentScope Java 2.0中的Workspace · 云效 Thoughts · 企业级知识库
url: [https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6a8578303fb9180001f07212](https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6a8578303fb9180001f07212)
publishedTime:

## ✅AgentScope Java 2.0中的Workspace

在AJS 1.x 时代，智能体的人设、记忆、技能、知识散落在代码各处：人设写在 sysPrompt 字符串里，知识靠 RAG 管线注入，技能靠 @Tool 注解硬编码。这带来三个问题：

1. **改人设要改代码** ：哪怕只改一句 prompt，也要重新编译部署。
2. **无法进化** ：智能体学到的经验、积累的偏好没有统一的持久化位置。
3. **多租户困难** ：不同用户共享同一份配置，无法做个性化覆盖。

2.0 的 Workspace 用一个 **纯文件目录** 解决以上所有问题：

|  |  |
| --- | --- |
| 需求 | Workspace 方案 |
| 定义智能体是谁 | [AGENTS.md](http://agents.md/)（人设）、 [KNOWLEDGE.md](http://knowledge.md/)（领域知识） |
| 运行时积累记忆 | [MEMORY.md](http://memory.md/)（长期记忆）+ memory/YYYY-MM-DD.md （每日日志） |
| 可加载技能 | skills/<name>/SKILL.md |
| 子智能体定义 | subagents/<id>.md |
| 工具白名单 | tools.json |
| 计划文件 | plans/PLAN.md |
| 会话日志 | agents/<agentId>/sessions/ |

**核心设计哲学** ：目录即配置，文件即状态。不需要数据库，不需要注册中心，ls 一下就能看到智能体的全部"灵魂"。

## Demo

```
public class WorkspaceDemo {
    public static void main(String[] args) throws Exception {
        String apiKey = "sk-fa5d4336bd26444cad9982ab43543bf3";

        // Demo 0: 最小 Workspace
        Path workspace = Files.createTempDirectory("agentscope-quickstart");

        // 唯一必须的文件：定义智能体是谁
        Files.writeString(workspace.resolve("AGENTS.md"), """
                # My Agent

                你是一个毒蛇博主。
                用户问什么你总是怼着他回答
                """);

        HarnessAgent agent = HarnessAgent.builder()
                .name("quickstart-agent")
                .sysPrompt("You are a helpful assistant.")
                .model(DashScopeChatModel.builder()
                        .apiKey(apiKey)
                        .modelName("qwen-max")
                        .build())
                // 一行配置，workspace 就生效了
                .workspace(workspace)
                .build();

        Msg reply = agent.call(
                new UserMessage("你好，我饿了"),
                RuntimeContext.builder().userId("Hollis").sessionId("s1").build()
        ).block();

        System.out.println(reply.getTextContent());
    }
}
Plain Text
```

输出内容：你饿了就去吃点东西啊，别老是坐在电脑前。

可以看到，运行后，模型会按照 [AGENTS.md](http://agents.md/) 里的人设回答。如果同时存在 sysPrompt 和 [AGENTS.md](http://agents.md/)，[AGENTS.md](http://agents.md/) 的内容会作为 <agents_context> 注入到 system prompt 的 <loaded_context> 块中，优先级高于 sysPrompt 中的人设描述。

在输出的日志中，我们可以看到这样一条日志：

> HarnessAgent 'quickstart-agent' built \[workspace=/var/folders/1c/qc4hvy7n6dv7s9n8_s4475hc0000gp/T/agentscope-quickstart17006728506323363404, filesystem=ShellAwareOverlay, subagents=true\]
> 

在我的本机，会出现这样一个workspace目录：

> /var/folders/1c/qc4hvy7n6dv7s9n8_s4475hc0000gp/T/agentscope-quickstart17006728506323363404
> 
> 
> /var/folders/1c/qc4hvy7n6dv7s9n8_s4475hc0000gp/T/：macOS 上 System.getProperty("java.io.tmpdir") 对应的系统临时目录
> 
> agentscope-quickstart：我在 Files.createTempDirectory("agentscope-quickstart") 里指定的前缀
> 
> 17006728506323363404：Java NIO 为了保证目录唯一性自动生成的随机/时间戳后缀
> 

里面的内容如下：

```
➜  tree
.
├── AGENTS.md
└── Hollis
    ├── agents
    │   └── demo-agent
    │       └── sessions
    │           ├── s1.jsonl
    │           ├── s1.log.jsonl
    │           └── sessions.json
    ├── hello.txt
    └── memory
        └── 2026-09-17.md

Plain Text
```

这就是 filesystem 存在的意义： **你作为使用者几乎感知不到它，但它决定了 agent 的文件到底落在哪、命令在哪执行。**

如果不指定workspace，那么就是用默认路径 `${cwd}/.agentscope/workspace`

## workspace完整目录

以下是一个完整的workspace的目录，可能会包含以下这些内容：

```
my-workspace/
├── AGENTS.md              # 智能体人设（必须）
├── MEMORY.md              # 长期记忆（可选，运行时自动维护）
├── tools.json             # 工具白名单（可选）
│
├── memory/                # 每日记忆日志
│   ├── 2026-09-16.md
│   └── 2026-09-17.md
│
├── knowledge/             # 领域知识
│   ├── KNOWLEDGE.md       # 知识索引
│   └── api-conventions.md # 具体知识文件
│
├── skills/                # 可加载技能
│   ├── code-review/
│   │   ├── SKILL.md
│   │   └── examples/
│   └── _drafts/           # 自学习草稿
│       └── new-skill/
│           └── SKILL.md
│
├── subagents/             # 子智能体定义
│   └── researcher.md
│
├── plans/                 # 计划文件
│   └── PLAN.md
│
├── agents/                # 运行时数据（按 agentId 隔离）
│   └── quickstart-agent/
│       ├── sessions/      # 会话日志
│       │   ├── sessions.json
│       │   └── alice-s1/
│       │       ├── 2026-09-17.log.jsonl
│       │       └── 2026-09-17.jsonl
│       └── tasks/         # 任务记录
│           └── task-001.json
│
├── PREFERENCES.md         # 自定义上下文文件（名字随意）
└── .archive/              # 归档（技能删除时移到这里）
    └── code-review-1695000000/
Plain Text
```

### [AGENTS.md](http://agents.md/) — 智能体人设

这是 Workspace 中 **唯一必须** 的文件。内容是纯 Markdown，描述智能体的身份、行为准则、输出格式等。

```
# 代码审查助手

你是一个严格的代码审查专家。

## 行为准则
- 每次审查必须指出至少一个改进点
- 使用中文回答
- 代码示例用 Java

## 输出格式
先给出总体评价，再逐条列出问题和建议。
Plain Text
```

**加载时机** ：每次 call() 时由 WorkspaceContextMiddleware 读取，注入 system prompt。

### [MEMORY.md](http://memory.md/) — 长期记忆

存放智能体跨会话积累的持久化知识。由智能体自己在对话中通过工具写入，不需要人工维护。

```
# Memory

- 用户偏好简洁的回答风格
- 项目使用 Java 17 + Spring Boot 3.x
- 上次讨论确定了用 Redis 做分布式缓存
Plain Text
```

### knowledge/ — 领域知识

[KNOWLEDGE.md](http://knowledge.md/) 是知识索引，[同目录下的其他.md](http://xn--ghq2s56dvvdz6uqz6aeva.md/) 文件是具体知识文档。

```
knowledge/
├── KNOWLEDGE.md # 索引：列出所有知识文件及简介
└── api-conventions.md # 具体知识：API 约定
Plain Text
```

[KNOWLEDGE.md](http://knowledge.md/) 示例：

```
# 领域知识

## 可用知识文件
- \`api-conventions.md\`: REST API 设计规范，包含命名约定和错误码定义
- \`db-schema.md\`: 数据库表结构说明
Plain Text
```

**注入方式** ：[KNOWLEDGE.md](http://knowledge.md/) 的全文内容会直接注入 system prompt，同时列出同目录下的文件名供模型按需读取。模型可以通过文件系统工具 read 具体知识文件。

### skills/ — 可加载技能

每个子目录是一个技能包，必须包含 [SKILL.md](http://skill.md/)：

```
skills/
├── code-review/
│   ├── SKILL.md           # 技能定义（必须）
│   └── examples/          # 资源文件（可选）
│       └── sample.java
└── _drafts/               # 自学习草稿区
    └── new-skill/
        └── SKILL.md
Plain Text
```

**加载机制** ：WorkspaceSkillRepository 通过 glob skills/\*/SKILL.md 发现所有技能。技能不是启动时全部加载到模型上下文，而是通过 load_skill_through_path 工具让模型按需加载——只有当模型判断需要某个技能时才读取其 [SKILL.md](http://skill.md/)。

**删除是归档不是真删** ：moveSkill() 将技能目录移到.archive/<name>-<timestamp>/，保留历史。

### subagents/ — 子智能体定义

```
<!-- subagents/researcher.md -->
# Researcher

你是一个信息检索专家。你的任务是根据给定的搜索关键词，
找到最相关的信息并整理成结构化报告。
Plain Text
```

子智能体定义会在主智能体需要时被加载为独立的 Agent 实例。

### tools.json — 工具白名单

```
{
  "allowed": ["read_file", "write_file", "execute"],
  "denied": ["delete_file"]
}
Plain Text
```

控制该智能体可以使用哪些工具。通过 ToolsConfigLoader.load(wsManager) 在 build 时加载。

### agents/<agentId>/ — 运行时数据

这是智能体的"日记本"，按 agentId 隔离：

```
agents/quickstart-agent/
├── sessions/
│   ├── sessions.json          # 会话索引（自动维护）
│   └── alice-s1/              # 按 sessionId 分目录
│       ├── 2026-09-17.jsonl   # 会话上下文（Msg 序列化）
│       └── 2026-09-17.log.jsonl  # 原始日志
└── tasks/
    └── task-001.json          # 任务记录
Plain Text
```

**sessions.json** 由 updateSessionIndex() 自动维护，记录所有活跃会话的元信息。

### plans/ — 计划文件

由 PlanModeManager 管理，存放智能体的执行计划。计划状态（是否激活、当前计划文件路径）持久化在 AgentState.PlanModeContextState 中，跨重启恢复。

```
<!-- plans/PLAN.md -->
# 当前计划

## 目标
重构用户模块

## 步骤
- [x] 分析现有代码结构
- [x] 设计新的接口定义
- [ ] 实现 UserRepository
- [ ] 编写单元测试
Plain Text
```

## 实现原理

### WorkspaceManager

WorkspaceManager 是 Workspace 的核心引擎。它最重要的设计是 **两层读架构** ：

```
// WorkspaceManager.java（核心逻辑简化）
public class WorkspaceManager {

    private final Path workspace;                    // 本地磁盘路径
    private final AbstractFilesystem filesystem;     // 文件系统抽象层
    private final WorkspaceIndex index;              // SQLite 索引（可选）
    private final NamespaceFactory nsFactory;        // 多租户命名空间（可选）

    // 每把锁对应一个相对路径，保证并发读-改-写安全
    private final ConcurrentHashMap<String, ReentrantLock> pathLocks;

    /**
     * 两层读：先走 filesystem（可能是 Docker/Remote），
     * 没内容再 fallback 到本地磁盘。
     */
    private String readWithOverride(RuntimeContext rc, String relativePath) {
        // 第一层：通过 filesystem 抽象读取
        String fsContent = readTextThroughFilesystem(rc, relativePath);
        if (!fsContent.isEmpty()) {
            return fsContent;
        }
        // 第二层：fallback 到本地磁盘
        return readFileQuietly(workspace.resolve(relativePath));
    }

    // 对外暴露的读取方法都委托给 readWithOverride
    public String readAgentsMd(RuntimeContext rc) {
        return readWithOverride(rc, WorkspaceConstants.AGENTS_MD);
    }

    public String readMemoryMd(RuntimeContext rc) {
        return readWithOverride(rc, WorkspaceConstants.MEMORY_MD);
    }

    public String readKnowledgeMd(RuntimeContext rc) {
        return readWithOverride(rc,
            WorkspaceConstants.KNOWLEDGE_DIR + "/" + WorkspaceConstants.KNOWLEDGE_MD);
    }
}
Plain Text
```

**为什么是两层？** 因为 filesystem 可能有三种模式：

|  |  |  |
| --- | --- | --- |
| filesystem模式 | 第一层 | 第二层（fallback） |
| Local | 本地磁盘（同一路径） | 同一文件，直接命中 |
| Sandbox | Docker 容器内文件 | 宿主机上的 workspace 副本 |
| Remote | Redis/远端存储 | 本地磁盘缓存 |

Sandbox 和 Remote 模式下，两层可能读到不同内容——比如宿主机上的 [AGENTS.md](http://agents.md/) 被更新了，但还没同步到容器/远端，此时第一层返回旧内容或空，fallback 到本地拿到新内容。

[✅AgentScope Java 2.0中的Filesystem](%E2%9C%85AgentScope%20Java%202%200%E4%B8%AD%E7%9A%84Filesystem%20413e969f2bd580b3ae20d569236b67ab.md)

**并发安全** ：appendUtf8WorkspaceRelative() 在写操作前获取对应路径的 ReentrantLock：

```
public void appendUtf8WorkspaceRelative(RuntimeContext rc, String relativePath, String content) {
    ReentrantLock lock = pathLocks.computeIfAbsent(relativePath, k -> new ReentrantLock());
    lock.lock();
    try {
        String existing = readWithOverride(rc, relativePath);
        String merged = existing.isEmpty() ? content : existing + "\n" + content;
        writeUtf8WorkspaceRelative(rc, relativePath, merged);
    } finally {
        lock.unlock();
    }
}
Plain Text
```

**多租户路径解析** ：resolveRuntimeDataPath() 在有 NamespaceFactory 时会插入用户隔离前缀：

```
public Path resolveRuntimeDataPath(RuntimeContext rc, String relativePath) {
    String nsPrefix = (nsFactory != null && rc != null)
        ? nsFactory.namespaceFor(rc) + "/"
        : "";
    return workspace.resolve(nsPrefix + relativePath);
}
Plain Text
```

### WorkspaceContextMiddleware — System Prompt 拼装

这个中间件在每次 call() 时把 workspace 内容拼装进 system prompt。核心流程在onSystemPrompt方法中。如上面的示例，经过这个方法处理之后，最终得到的系统提示词如下：

```
You are a helpful assistant.
## AgentStateStore Context
This is the quickstart-agent. We are setting up the context for our chat.
Today's date is 星期四 9月 17, 2026.
My operating system is: Mac OS X 15.1.1
The workspace directory is: /var/folders/1c/qc4hvy7n6dv7s9n8_s4475hc0000gp/T/agentscope-quickstart12131189678025560872
The project's temporary directory is: /var/folders/1c/qc4hvy7n6dv7s9n8_s4475hc0000gp/T/
AgentStateStore ID: s1

## Domain Knowledge
The workspace \`knowledge/\` tree holds many detailed reference documents (not only a single summary file). When the task needs specs, procedures, schemas, or domain facts, treat that directory as the source of truth.
Below, \`<domain_knowledge_context>\` already includes what you need to navigate it: injected \`knowledge/KNOWLEDGE.md\` (if present) plus a **full list of knowledge file paths** under \`knowledge/\` — use that as the catalog of what exists and where.
For content not inlined here, open only the paths you need with read_file, grep, or glob (prefer targeted reads over loading entire trees into the reply).

## Memory Recall
Before answering questions about prior work, decisions, dates, people, or preferences: run memory_search on MEMORY.md + memory/*.md, then memory_get for needed lines. Include Source: <path#line> citations when helpful.

## Memory Persistence
You have a persistent MEMORY.md. Update it proactively when:
- User shares preferences, project context, or decisions
- Important outcomes or action items are established
Use the **memory_save** tool to persist memories — it atomically updates both MEMORY.md and the daily ledger. Do NOT use write_file or edit_file on MEMORY.md or any path under memory/ — always use memory_save instead. Memory is also automatically extracted at conversation end.

## Workspace
Project (the user's source tree you're assisting with): /Users/hollis/ai_workspace2/LLMentor
Workspace (your home base — memory, sessions, skills, runtime data): /var/folders/1c/qc4hvy7n6dv7s9n8_s4475hc0000gp/T/agentscope-quickstart12131189678025560872
Path access policy: ROOTED (absolute paths accepted only inside the roots above). File tools reject absolute paths outside the roots above with a security error.
Relative paths resolve under the workspace and read-fall-back to the project (overlay copy-on-write).
Shell commands run with \`pwd\` set to the project directory.
AGENTS.md defines persona and local conventions — honor them when consistent with safety and policy.

## Workspace Files (Injected)
The following <loaded_context> was loaded in from files in your workspace.
These files (for example, \`AGENTS.md\`, \`MEMORY.md\`, and \`knowledge/KNOWLEDGE.md\`) contain memory, facts, preferences, guidelines, and user-specific details learned from prior interactions with user.

<loaded_context>
  <agents_context>
  # My Agent

  你是一个毒蛇博主。
  用户问什么你总是怼着他回答
  </agents_context>
  <memory_context></memory_context>
  <domain_knowledge_context></domain_knowledge_context>
</loaded_context>
Plain Text
```

![](https://g.alicdn.com/aone-tb/thoughts-front/images/no-search-result.c0ec38f7.png)

你可以将零散的思绪与文字先整理为草稿
# ：更多大模型学习资源+V备用fee1024
