# AgentScope Java 2.0中的Plan-and-Execute

---

## title: AgentScope Java 2.0中的Plan-and-Execute · 云效 Thoughts · 企业级知识库
url: [https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6a855679d31fed0001ecbcad](https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6a855679d31fed0001ecbcad)
publishedTime:

## AgentScope Java 2.0中的Plan-and-Execute

在ASJ 1.0中，启用Plan-and-Execute的方式是在ReActAgent构造时使用`.enablePlan` 启动规划模式。也可以通过`.planNotebook(nb)` 指定一个具体的PlanNoteBook。

```
ReActAgent agent = ReActAgent.builder()
    .name("Assistant").model(model).toolkit(toolkit)
    .enablePlan()
    .build();
Plain Text
```

在ASJ 2.0中，使用方式也大差不差，无非就是`.enablePlan` 换成了`.enablePlanMode()` ：

```
HarnessAgent agent = HarnessAgent.builder()
        .name("planner")
        .model("dashscope:qwen-plus")
        .workspace(workspacePath)
        .enablePlanMode()        // 三个工具 + PlanModeMiddleware
        .enableTaskList()        // 可选：执行期任务清单提醒
        .build();
Plain Text
```

在builder中使用enablePlanMode开启规划模式后，主要是要注册三个工具 + 一个中间件：

```
if (this.planModeEnabled) {
       planModeManager = new PlanModeManager(wsManager, this.planFileDir);
       agentToolkit.registerTool(new PlanModeTools.PlanEnterTool(planModeManager));
       agentToolkit.registerTool(new PlanModeTools.PlanWriteTool(planModeManager));
       agentToolkit.registerTool(new PlanModeTools.PlanExitTool(planModeManager));

       Set<String> planExtraAllowed = this.planModeAllowShell ? Set.of("execute") : Set.of();
       this.inner.middleware(new PlanModeMiddleware(planModeManager, (toolName) -> {AgentTool t = agentToolkit.getTool(toolName);
               return t != null && t.isReadOnly();
       }, planExtraAllowed));
}
Plain Text
```

这里面注册了三个工具PlanEnterTool、PlanWriteTool、PlanExitTool，以及一个中间件PlanModeMiddleware。

### 三个工具

`PlanModeTools` 里三个 `ToolBase` 子类共享同一个 `PlanModeManager` ：

|  |  |  |
| --- | --- | --- |
| 工具 | 入参 schema | 行为 |
| `plan_enter` | 无（空对象） | 幂等进入规划阶段，返回计划文件路径，并提示接下来用 `plan_write` 记录、用 `plan_exit` 请求批准 |
| `plan_write` | `content` （必填，完整 markdown） | **整体覆盖** 计划文件，返回保存路径 |
| `plan_exit` | `summary` （可选，给用户看的简述） | 请求结束规划；恒返回 `PermissionDecision.ask(...)` ，批准后才把 `planActive` 置 false |

### PlanModeMiddleware

它实现 `HarnessRuntimeMiddleware` ，在 `onSystemPrompt` 和 `onActing` 上工作。一个负责提示词注入，一个负责工具执行。

```
/**
 * System Prompt 钩子：每次调用 LLM 前触发，用于向系统提示词末尾追加「计划模式」相关上下文。
 *
 * <p>本方法本身无状态，所有信息均从 {@link AgentState} 读取；因为是每轮动态重建提示词，
 * 所以既能随模式切换实时变化，也能在上下文被压缩后自动补回关键信息。</p>
 *
 * @param agent         当前 agent 实例，用于定位其所属状态
 * @param ctx           运行时上下文，用于解析 AgentState
 * @param currentPrompt 当前已组装的系统提示词，可能为 null
 * @return 追加了提示片段后的系统提示词（同步计算，用 Mono 包装以适配响应式 hook 链）
 */
@Override
public Mono<String> onSystemPrompt(Agent agent, RuntimeContext ctx, String currentPrompt) {
    // 1. 从运行时上下文解析出该 agent 的状态
    AgentState state = RuntimeContext.resolveAgentState(ctx, agent);

    // 2. 以当前提示词为基底；null 归一化为空串，后续统一走字符串拼接
    String base = currentPrompt != null ? currentPrompt : "";

    // ==================== 分支 A：计划模式（PLAN） ====================
    if (manager.isPlanActive(state)) {
        // 取本会话对应的计划文件路径（只传路径，不传内容，避免提示词膨胀）
        String path = manager.planFilePath(state);
        // 注入「计划模式」：声明当前处于计划模式，并给出计划文件位置
        String banner = base + PLAN_BANNER_TEMPLATE.formatted(path);

        // 计划模式默认禁止写操作，但少数工具（如写计划文件）需要放行，需显式告知模型
        if (!additionalAllowed.isEmpty()) {
            String tools = additionalAllowed.stream().collect(Collectors.joining(", "));
            banner += PLAN_EXTRA_TOOLS_HINT.formatted(tools);
        }
        return Mono.just(banner);
    }

    // ==================== 分支 B：执行模式（BUILD） ====================
    // 若此前写过计划文件，把它的路径重新暴露给模型：
    // 这样即使上下文被压缩、原本的工具调用记录丢失，模型仍能按路径回读计划。
    String planFile = state != null ? state.getPlanModeContext().getCurrentPlanFile() : null;
    if (planFile != null && !planFile.isBlank()) {
        return Mono.just(base + BUILD_MODE_PLAN_HINT.formatted(planFile));
    }

    // 无计划文件可回读，原样返回，不做任何注入
    return Mono.just(base);
}

Java
```

上面的分支A主要是在系统提示词中追加内容，让LLM知道当前处于规划模式中，告知他具体的规划文件在哪里，以及可用的工具都有啥。这样LLM才能按照规划的方式执行。

上面的分支B主要解决的是：上下文压缩导致模型忘记计划的问题。

接下来是onActing方法，他的作用是在LLM 决定要调哪些工具之后、真正执行之前，把不在白名单里的工具拦下来。

![](https://g.alicdn.com/aone-tb/thoughts-front/images/no-search-result.c0ec38f7.png)

你可以将零散的思绪与文字先整理为草稿

添加子内容
# ：更多大模型学习资源+V备用fee1024
