# ✅AgentScope Java 2.0中的HarnessAgent

---

## title: ✅AgentScope Java 2.0中的HarnessAgent · 云效 Thoughts · 企业级知识库
url: [https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6a85502ca7c8ff000134f660](https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6a85502ca7c8ff000134f660)
publishedTime:

## ✅AgentScope Java 2.0中的HarnessAgent

HarnessAgent 是 agentscope-java v2 在 agentscope-harness 模块里提供的高层 API。它把底层 ReActAgent 包装了一层，专门解决"把一个 ReAct 循环变成可长期运行、可工程化部署的 Agent"这件事。如果你只是写一个简单的 ReAct 演示，可以直接用 ReActAgent.builder()；如果你需要工作区文件系统、长期记忆、上下文压缩、沙箱、子 Agent、Skill、Plan Mode 或 MCP 工具注册，就应该用 HarnessAgent。

```
import io.agentscope.core.message.Msg;
import io.agentscope.core.agent.RuntimeContext;
import io.agentscope.core.model.GenerateOptions;
import io.agentscope.extensions.model.dashscope.DashScopeChatModel;
import io.agentscope.harness.agent.HarnessAgent;

public class HarnessDemo {
    public static void main(String[] args) {
        var model = DashScopeChatModel.builder()
                .apiKey(System.getenv("DASHSCOPE_API_KEY"))
                .modelName("qwen-max")
                .defaultOptions(GenerateOptions.builder().build())
                .build();

        HarnessAgent agent = HarnessAgent.builder()
                .name("coder")
                .model(model)
                .sysPrompt("你是一名 Java 专家，回答简洁。")
                .build();

        Msg reply = agent.call("帮我写一个快速排序", RuntimeContext.empty()).block();
        System.out.println(reply.getTextContent());
    }
}
Plain Text
```

HarnessAgent 内部持有一个 ReActAgent delegate，所有 call() / streamEvents() / observe() 最终都会委托给它。Builder 上大部分的模型、toolkit、maxIters、generateOptions 等配置都是透传到内部 ReActAgent.Builder 的。你可以把 HarnessAgent 理解为：先配好一个 ReActAgent，再按顺序给它套上 sandbox / workspace / memory / compaction / subagent / skill / plan-mode 这些中间件，最后注册一批 harness 专属工具。

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1787151819036-212c5038-080c-42bb-aa22-20979924514f.png)

HarnessAgent.Builder 的方法可以分成两大类：一类是 **透传到 ReActAgent 的基础配置** ，另一类是 **Harness 专属配置** 。它在 ReActAgent 之上叠加的能力可以分成几类：

- **工作区与上下文加载** ：自动读取工作区里的 [AGENTS.md](http://agents.md/)、[MEMORY.md](http://memory.md/)、[KNOWLEDGE.md](http://knowledge.md/)，并把它们注入 system prompt。
- **可插拔文件系统** ：支持本地文件系统、沙箱文件系统、远程/复合文件系统。

[✅AgentScope Java 2.0中的Filesystem](%E2%9C%85AgentScope%20Java%202%200%E4%B8%AD%E7%9A%84Filesystem%20413e969f2bd580b3ae20d569236b67ab.md)

Agent 干活离不开文件：读代码、写报告、改配置、搜日志、跑 shell 命令。一个 naive 的做法是在工具代码里直接写死 java.nio.file.Files，但这样会带来三个硬伤： AgentScope 2 的做法是把"age

LLMentor

- **上下文压缩** ：CompactionMiddleware 对话摘要压缩 + ToolResultEvictionMiddleware 大工具结果卸载。

[✅AgentScope Java 2.0中的上下文压缩](%E2%9C%85AgentScope%20Java%202%200%E4%B8%AD%E7%9A%84%E4%B8%8A%E4%B8%8B%E6%96%87%E5%8E%8B%E7%BC%A9%20413e969f2bd58007b36ed2bc87be9838.md)

前面介绍了说ASJ 2中把Memory给干掉了，但是我们介绍ASJ 1.0的时候，说过一个上下文自动压缩，他也是基于Memory机制扩展的。那么2.0中又是则呢么做的呢？ 2.0 里这套机制部以 middleware 形式插到 onRea

LLMentor

```
import io.agentscope.harness.agent.filesystem.spec.LocalFilesystemSpec;
import io.agentscope.harness.agent.memory.compaction.CompactionConfig;
import io.agentscope.harness.agent.memory.compaction.ToolResultEvictionConfig;
import java.nio.file.Path;

HarnessAgent agent = HarnessAgent.builder()
        .name("file-coder")
        .model(model)
        .workspace(Path.of("./my-agent-workspace"))
        .filesystem(LocalFilesystemSpec.builder()
                .rootPath(Path.of("./my-agent-workspace"))
                .build())
        .compaction(CompactionConfig.builder()
                .triggerMessages(30)
                .keepMessages(10)
                .build())
        .toolResultEviction(ToolResultEvictionConfig.defaults())
        .build();
Plain Text
```

- **长期记忆** ：MemoryFlushMiddleware 把事实 flush 到 memory/YYYY-MM-DD.md，MemoryMaintenanceMiddleware 做合并与维护。

[✅AgentScope Java 2.0中的长期记忆](%E2%9C%85AgentScope%20Java%202%200%E4%B8%AD%E7%9A%84%E9%95%BF%E6%9C%9F%E8%AE%B0%E5%BF%86%20413e969f2bd580b6add4fd2f9e71291d.md)

在ASJ 1.0中，长期记忆是靠外部能力支持的，比如直接用百炼、mem0的长期记忆的能力。在ASJ 2.0中，改了一种新的方式，采用内置开箱即用的方式，将长期记忆与工作区文件统一管理。 这个长期记忆保存在这里： 这里可以看到其实还是分了两

LLMentor

- **子 Agent 编排** ：通过 task / task_output 等工具同步或后台运行子 agent。

```
import io.agentscope.harness.agent.subagent.SubagentDeclaration;
import io.agentscope.harness.agent.subagent.SubagentDeclaration.WorkspaceMode;
import java.nio.file.Path;
import java.util.List;

HarnessAgent parent = HarnessAgent.builder()
        .name("parent")
        .model(model)
        .workspace(Path.of("./parent-ws"))
        .subagent(SubagentDeclaration.builder()
                .name("researcher")
                .description("负责搜索和整理资料")
                .workspace(Path.of("./defs/researcher"))
                .workspaceMode(WorkspaceMode.ISOLATED)
                .model("qwen-max")
                .tools(List.of("read_file", "grep_files", "search_web"))
                .build())
        .build();
Plain Text
```

- **Skill 体系** ：支持 AgentSkillRepository 动态加载 skill，也支持 skill_manage 工具让 agent 自己创建/修改 skill。

[✅AgentScope Java 2.0中的Skill](%E2%9C%85AgentScope%20Java%202%200%E4%B8%AD%E7%9A%84Skill%20413e969f2bd58054bfdbc4a98a0362fb.md)

在1.0中，我们想要给一个Agent注册Skill，需要用SkillBox，用如下方式加载skill和注册到agent上： 2.0 里 SkillBox 类和 Builder.skillBox(...) 方法被标记为 @Deprecate

LLMentor

```
import io.agentscope.core.skill.repository.FileSystemSkillRepository;
import io.agentscope.harness.agent.tool.SkillManageConfig;
import java.nio.file.Path;

HarnessAgent agent = HarnessAgent.builder()
        .name("skill-coder")
        .model(model)
        .workspace(Path.of("./skill-ws"))
        .skillRepository(new FileSystemSkillRepository(Path.of("./skills")))
        .enableSkills("code-review", "unit-test")
        .enableSkillManageTool(SkillManageConfig.defaults())
        .enableSkillCurator(SkillCuratorConfig.defaults())
        .build();
Plain Text
```

- **Plan Mode** ：只读设计阶段，配合 plan_enter / plan_write / plan_exit 工具。

#### AgentScope Java 2.0中的Plan-and-Execute

在ASJ 1.0中，启用Plan-and-Execute的方式是在ReActAgent构造时使用.enablePlan 启动规划模式。也可以通过.planNotebook(nb) 指定一个具体的PlanNoteBook。 在ASJ 2.0

LLMentor

```
HarnessAgent agent = HarnessAgent.builder()
        .name("planner")
        .model(model)
        .workspace(Path.of("./plan-ws"))
        .enablePlanMode()
        .allowShellInPlanMode()
        .planFileDirectory("plans")
        .build();

RuntimeContext ctx = RuntimeContext.empty();
agent.enterPlanMode(ctx);
// 此时 agent 只能调用只读工具，plan 输出写到 plans/ 下
agent.exitPlanMode(ctx);
boolean active = agent.isPlanModeActive(ctx);
Plain Text
```

- **MCP 与工具过滤** ：读取 workspace/tools.json 注册 MCP server，并做 allow/deny 过滤。
- **持久化与多租户** ：基于 AgentStateStore 按 (userId, sessionId) 隔离状态，同一 session 调用自动串行。

[✅AgentScope Java 2.0中的持久化与多租户](%E2%9C%85AgentScope%20Java%202%200%E4%B8%AD%E7%9A%84%E6%8C%81%E4%B9%85%E5%8C%96%E4%B8%8E%E5%A4%9A%E7%A7%9F%E6%88%B7%20413e969f2bd580ffb814d499a61717fc.md)

前面介绍记忆的时候，我们提到过AgentState，其实ASJ 2中的持久化与多租户，都是靠AgentState和AgentStateStore来实现的（代替了1.0中的Memory） 持久化 AgentState AgentState

LLMentor

![](https://g.alicdn.com/aone-tb/thoughts-front/images/no-search-result.c0ec38f7.png)

你可以将零散的思绪与文字先整理为草稿
# ：更多大模型学习资源+V备用fee1024
