# ✅AgentScope Java 2.0中的Sandbox

---

## title: ✅AgentScope Java 2.0中的Sandbox · 云效 Thoughts · 企业级知识库
url: [https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6aa7b77f51b14400012dc3ab](https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6aa7b77f51b14400012dc3ab)
publishedTime:

## ✅AgentScope Java 2.0中的Sandbox

AgentScope 的 **文件系统（Filesystem）** 解决了"agent 读写文件"的抽象问题，但默认模式（本地 + shell）下，agent 的命令直接跑在宿主机上。一旦 agent 接收到不可信的输入、或者 LLM 幻觉出 rm -rf / 之类的命令，宿主机就会遭殃。

**沙箱（Sandbox）** 把 agent 的文件操作和命令执行整体搬到隔离环境里，宿主保持原样。它带来三个额外收益：

1. **执行边界** ：不可信输入、可疑脚本、rm -rf 类的命令全部被容器/远程沙箱吸收。
2. **跨 call 恢复（Cross-call recovery）** ：不仅会话状态能恢复，pip install、npm install、生成的临时文件（也就是 **可执行环境本身** ）也会被快照，下一次 call() 在同一个沙箱里继续，不用重装。
3. **多副本友好（Multi-replica friendly）** ：多个副本服务同一个逻辑用户时，沙箱状态可以共享一个 slot，任意节点都能恢复同一个 workspace。

> 沙箱与文件系统是 **同一套 API 的两种部署形态** 。agent 代码、toolkit、[AGENTS.md](http://agents.md/) 都不用改，只换.filesystem(...) 的 spec 即可切换。
> 

先来一个简单的Demo感受一下，我们把前面的filesystem设置为DockerFilesystemSpec：

```
import io.agentscope.core.agent.RuntimeContext;
import io.agentscope.extensions.model.dashscope.DashScopeChatModel;
import io.agentscope.harness.agent.HarnessAgent;
import io.agentscope.harness.agent.sandbox.impl.docker.DockerFilesystemSpec;
import io.agentscope.harness.agent.sandbox.impl.docker.DockerSandboxClient;
import io.agentscope.harness.agent.sandbox.impl.docker.DockerSandboxClientOptions;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;

public class SandBoxSystemDemo {
    public static void main(String[] args) throws IOException {

        String apiKey = "sk-3d28eae05209445f99ddae41857e393d";

        Path workspace = Files.createTempDirectory("hollisDemo");

        HarnessAgent agent = HarnessAgent.builder()
                .name("code-agent")
                .model(DashScopeChatModel.builder()
                        .apiKey(apiKey)
                        .modelName("qwen-max")
                        .build())
                .workspace(workspace)
                .filesystem(new DockerFilesystemSpec()
                        .image("ubuntu:latest"))
                .build();

        agent.call("创建 hello.txt 写入 hi，然后执行 cat hello.txt", RuntimeContext.builder()
                .userId("Hollis")
                .sessionId("c1")
                .build()).block();
    }
}
Plain Text
```

因为我们需要用到本地的docker，所以需要提前安装好docker，然后运行以上代码，如下图，左侧是IDEA的运行页面，右侧是Docker Desktop的页面，可以看到运行代码后，自动创建了一个docker容器，然后在容器中创建了对应的workspace相关文件：

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1791271606568-8b169fe9-f6bd-4eba-9558-2a46103747b8.png)

（这个过程时间比较短，因为ASJ会在运行结束后自动把容器销毁，很可能你还没找到文件， 容器就被销毁了。大家如果想要复现的话，可以在SandboxLifecycleMiddleware的releaseForCall方法中打一个断点，然后通过debug方式运行就能看到了。）

### DockerFilesystemSpec

前面我们用了一个DockerFilesystemSpec，他是SandboxFilesystemSpec的实现，用来定义Docker作为沙箱的相关配置的。可以理解为是一个Docker沙箱的说明书。

这里面包括了SandboxClient、DockerSandboxClientOptions、SandboxSnapshotSpec以及WorkspaceSpec

```
public class DockerFilesystemSpec extends SandboxFilesystemSpec {

    private SandboxClient<?> client;
    private final DockerSandboxClientOptions options = new DockerSandboxClientOptions();
    private SandboxSnapshotSpec snapshotSpec = new NoopSnapshotSpec();
    private WorkspaceSpec defaultWorkspaceSpec = new WorkspaceSpec();
}
Plain Text
```

**SandboxClient就是真正“生产沙箱实例”的工厂（DockerSandboxClient 的 create() 返回 DockerSandbox 对象）。** 每种后端（Docker/K8s/E2B/Daytona/AgentRun）都有自己的 SandboxClient 实现。

|  |  |
| --- | --- |
| 后端 | 适合 |
| **Docker** | 本地开发 / 单机 / 信任 shell |
| **Kubernetes** | 自建 K8s 集群；完全基于agent-sandbox （SandboxClaim / WarmPool），工作区持久化靠 PVC（见下文） |
| **Daytona** | 通用托管沙箱 HTTP API |
| **E2B** | 通用托管沙箱 + 平台原生快照 |
| **AgentRun** | 阿里云托管沙箱（函数计算 FC 3.0），实例级 NAS / OSS 动态挂载，中国大陆区域低延迟。在 Harness 里和 Docker / K8s / Daytona / E2B 等后端等价对待，模板配置 / RAM 权限 / NAS-first 等接入细节归在 integration 文档下 |

这个client，正常使用不需要设置，因为他会由 `options.createClient()` 自动创建默认的 `DockerSandboxClient` 。只有当你想换掉客户端实现（比如测试时注入 mock、或者复用同一个客户端实例）才用 `.client(...)` ：

```
@Override
protected SandboxClient<?> createClient() {
    return client != null ? client : options.createClient();  // 优先用注入的，否则用 options 自带的工厂
}
Plain Text
```

**DockerSandboxClientOptions描述“容器长什么样”，比如前面我们设置的image就是一个非常关键的配置。除了image，还有workspaceRoot、environment、memorySizeBytes、cpuCount、exposedPorts、network、additionalRunArgs等。默认值：镜像 ubuntu:22.04、工作区 /workspace、禁网。**

**SnapshotSpec 是用来配置工作区快照策略的，五种内置策略如下：**

|  |  |  |
| --- | --- | --- |
| Spec | 何时用 | 备注 |
| NoopSnapshotSpec （默认） | 不持久化，容器消失就冷启动 | 本地开发 |
| LocalSnapshotSpec(basePath) | 单机长运行，快照存本地目录 | {basePath}/{sessionId}.tar |
| OssSnapshotSpec(ossClient, bucket, prefix) | 多副本，OSS/S3 兼容 | 阿里云 OSS 等 |
| RedisSnapshotSpec | 多副本，低延迟，小 workspace | Redis |
| JdbcSnapshotSpec | 多副本，已有关系型数据库 | MySQL BLOB |

**何时触发快照**

- **stop()** **末尾** ：如果 snapshot.isPersistenceEnabled()，调用 doPersistWorkspace() 把 workspace 打成 tar 流，交给 snapshot.persist(archive) 写入后端。
- **start()** **的 Branch B/C** （后面会讲）：调用 snapshot.restore() 拿回 tar 流，doHydrateWorkspace(archive) 解压到 workspace root。

**用法示例**

```
.filesystem(new DockerFilesystemSpec()
    .image("ubuntu:24.04")
    .snapshotSpec(new OssSnapshotSpec(ossClient, "my-bucket", "agentscope/")))

// 本地快照
.filesystem(new DockerFilesystemSpec()
    .image("ubuntu:24.04")
    .snapshotSpec(new LocalSnapshotSpec("/tmp/sandbox-snapshots")))
Plain Text
```

**defaultWorkspaceSpec 用来声明沙箱第一次启动时工作区里该有什么（来自 WorkspaceSpec）** ：

- `root` — 工作区路径（默认 `/workspace` ，和 options 的 workspaceRoot 对应）
- `entries` — 启动时要物化的条目： `FileEntry` （直接写入内容的文件）、目录、 `BindMountEntry` （Docker 下转成 `v host:container` 挂载）
- `environment` — 注入每次 exec 的环境变量

默认是“空工作区”。注意字段名带 **default** 的原因：父类 `toSandboxContext()` 会以它为基础副本，再自动叠加 `__workspace_projection__` 条目（把宿主机 workspace 的 `AGENTS.md` 、 `skills/` 等投影进容器）——所以最终生效的 WorkspaceSpec = defaultWorkspaceSpec + 投影。

**一句话总结：client 决定“谁来造沙箱”，options 决定“容器长什么样”，snapshotSpec 决定“文件死后去哪”，defaultWorkspaceSpec 决定“文件生来有什么”。**

### 装配机制

有了DockerFilesystemSpec之后，为啥就能实现在沙箱中运行了呢，这就要需要了解ASJ中的HarnessAgent针对沙箱的装配机制了，入口在build方法中，流程如下：

```
HarnessAgent.builder()
    .filesystem(new DockerFilesystemSpec().image("ubuntu:24.04"))
    .build()
        │
        ▼
    sandboxFilesystemSpec.toSandboxContext(resolvedWorkspace)
        │  构造 SandboxContext { client, clientOptions, snapshotSpec,
        │                       workspaceSpec(含投影), isolationScope }
        ▼
    new SandboxBackedFilesystem()     // 稳定代理，volatile sandbox 字段
        │
        ▼
    new SandboxManager(client, stateStore, agentId, executionGuard)
        │
        ▼
    new SandboxLifecycleMiddleware(sandboxManager, sandboxFsProxy)
        │
        ▼
    inner.middleware(sandboxLifecycleMw)   // 注册到 ReActAgent
Plain Text
```

以上流程，最终目的是在Agent上挂一个SandboxLifecycleMiddleware，这样就能实现在Agent运行过程中利用沙箱来处理操作了。而SandboxLifecycleMiddleware的构造过程需要一个SandManager，这玩意你就理解用它来操作沙箱的，释放、获取、持久化等都要靠他。这就不展开了。

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1791273400005-5c93d0ed-f85d-45ab-af03-eacdfc3eeef5.png)

### SandboxLifecycleMiddleware

**SandboxLifecycleMiddleware** 是每次 agent 调用的沙箱生命周期管家：调用开始前把一个运行中的沙箱准备就绪并绑定给本次调用，调用结束后无论成败都把沙箱妥善归档、销毁、解绑。 **它解决的核心问题是——沙箱这么重的东西（Docker 容器），如何安全地挂到轻量的、可并发的 agent 调用上。**

SandboxLifecycleMiddleware中有几个关键方法，分别是acquireForCall、releaseForCall，这两个方法的执行逻辑如下：

```
acquireForCall(ctx):
  1. 读 SandboxContext
  2. 执行 beforeStartCallback（可选，用于 .skills-cache 预置）
  3. sandboxManager.acquire(sandboxContext, ctx) → SandboxAcquireResult
     └─ 4 优先级：external sandbox > external state > persisted state > create
  4. sandbox.start()  → 4-Branch 启动
  5. filesystemProxy.setSandbox(sandbox)  → 注入到代理
  6. currentAcquireResult.set(result)
Plain Text
```

```
releaseForCall(ctx):
  1. sandboxManager.persistState(result, ...)  → 序列化 state 到 stateStore
  2. sandboxManager.release(result)            → stop + shutdown
  3. result.getLease().close()                 → 释放 guard
  4. filesystemProxy.setSandbox(null)          → 清理代理
Plain Text
```

### 4-Branch 启动逻辑（AbstractBaseSandbox.start）

前面的acquireForCall过程中，会启动沙箱，但是沙箱启动不是简单的"创建容器就完事"。

AbstractBaseSandbox.start() 要回答一个核心问题：

**这次拿到的“工作区”是空的、是上次的残留、还是能还原上次的内容？**

为此它只依赖两个持久化字段：

- workspaceRootReady：他表示 **上一次已就绪的工作区是“已经初始化好、并有理由被认为值得信任”的。**
- snapshot：上次 stop() 打出的工作区 tar 快照。isRestorable() 判断对应的 tar 是否真的存在

实现了一个 **4-Branch 决策树** ，根据"上次 stop 时 workspace 是否就绪"和"快照是否可恢复"两条布尔分支，选择最合适的初始化路径：

```
┌──────────────────────────────┐
                    │ state.workspaceRootReady ?   │
                    └──────────────────────────────┘
                       │                    │
                      true                 false
                       │                    │
         ┌─────────────┴──────────┐   ┌─────┴─────────────────┐
         │ probe test -d root     │   │ snapshot 可恢复?       │
         └─────────────┬──────────┘   └─────┬─────────────────┘
                  yes / \ no           yes / \ no
                   /     \                /     \
            Branch A   Branch B      Branch C   Branch D
            (最快)     (恢复)         (恢复)     (冷启动)
Plain Text
```

|  |  |  |  |
| --- | --- | --- | --- |
| 分支 | 场景 | 条件 | 动作 |
| **A** | 容器没被删除且可复用 | workspaceRootReady=true 且 test -d 通过（容器还在、目录还在） | 不恢复快照，只重新物化 ephemeral 条目 |
| **B** | 容器还在 running，但 /workspace 被删了 | workspaceRootReady=true 但目录没了（容器还活着，/workspace 被删/挂载丢了），且快照可用 | doSetupWorkspace()（mkdir -p）→ snapshot.restore() + 从快照 hydrate → 再物化 ephemeral 条目 |
| **C** | 上一次正常 stop，容器被删 | workspaceRootReady=false 但快照可用（典型：容器被 docker rm 后重建了新容器） | 建目录 → 从快照 hydrate → 应用全部 spec 条目 |
| **D** | 全新 scope 的第一次调用 | workspaceRootReady=false 且无可用快照 | 全新初始化：建目录 → 应用全部 spec 条目 |

`ephemeral` 的语义是：这类条目永远不会被打进快照，所以每次 start 都必须重新写一遍（适合动态注入的配置、临时凭据、运行时路径等）。

`hydrate` 的语义是： 把一份 tar 归档解包进沙箱的工作区根目录。

**DockerSandbox 的容器生命周期**

DockerSandbox.start() 在调用 super.start() 之前，先确保容器运行：

```
doEnsureContainerRunning()
  ├─ inspectContainerState(containerId)
  │    ├─ RUNNING → 直接复用
  │    ├─ STOPPED → docker start containerId
  │    └─ UNKNOWN (not found) → 创建新容器，workspaceRootReady=false
  └─ super.start()  // 4-Branch 逻辑
Plain Text
```

容器创建命令：

```
docker run -d --name agentscope-sandbox-{sessionId} \
    -e KEY=VALUE \
    --memory=... --cpus=... \
    --network=none \
    -p 8080:8080 \
    -v /host/path:/workspace/path:ro \
    ubuntu:24.04 sh -c "while :; do sleep 3600; done"
Plain Text
```

- 容器名固定为 agentscope-sandbox-{sessionId}。
- 默认 --network=none（完全断网），可通过.network("bridge") 放开。
- 用 while:; do sleep 3600; done 让容器保持存活，等待 docker exec。
- 不依赖 docker-java 库，只用 ProcessBuilder 调 docker CLI。

### IsolationScope

前面我们提到，沙箱的配置中有一些关键参数，其中IsolationScope就比较关键，

```
.filesystem(new DockerFilesystemSpec()
        .image("ubuntu:latest")
        .isolationScope(IsolationScope.USER)
        .snapshotSpec(new LocalSnapshotSpec(snapshotDir)))
Plain Text
```

IsolationScope有以下几种：

|  |  |  |
| --- | --- | --- |
| Scope | 共享规则 | 典型场景 |
| USER （默认） | 同一userId的所有 session 共享；userId 缺失时降级到 SESSION | 多用户 SaaS，每个用户跨对话保留一个 workspace |
| SESSION | 每个 sessionId 独立 | 严格每对话隔离 |
| AGENT | 本 agent 的所有户/session 共享 | 公共工具型 agent，共享知识库 |
| GLOBAL | 整个 store 一个共享槽 | 慎用 |

> **USER 降级规则** ：当 IsolationScope.USER 生效但 userId 缺失时，自动降级到 SESSION 用 sessionId。这意味着你不需要为缺失的 userId 做防御——沙箱会优雅降级。
> 

**状态存储：SessionSandboxStateStore**

沙箱元数据（容器 ID、快照指针、workspace-ready 标记）持久化在 SessionSandboxStateStore 中，它把 SandboxIsolationKey 编码成 AgentStateStore 的 sessionId 字段：

```
private String slotSessionId(SandboxIsolationKey key) {
    return switch (key.getScope()) {
        case SESSION -> "sandbox/session/" + key.getValue();
        case USER    -> "sandbox/user/" + agentId + "/" + key.getValue();
        case AGENT   -> "sandbox/agent/" + agentId;
        case GLOBAL  -> "sandbox/global";
    };
}
Plain Text
```

> 沙箱状态与 agent 运行时状态共用同一个 AgentStateStore。提供分布式 AgentStateStore（如 Redis）就自动启用跨副本沙箱恢复——零额外配置。
> 

### 并发控制（SandboxExecutionGuard）

在 USER / AGENT / GLOBAL 模式下，跨副本的两个请求可能同时服务同一个用户，都写同一个槽位——last writer wins。如果需要串行化，需要 SandboxExecutionGuard

```
@FunctionalInterface
public interface SandboxExecutionGuard {
    SandboxLease tryEnter(SandboxIsolationKey key) throws InterruptedException;

    static SandboxExecutionGuard noop() { return NoopSandboxExecutionGuard.INSTANCE; }
}
Plain Text
```

- tryEnter 阻塞直到拿到执行权，返回的 SandboxLease 在 close() 时释放。
- Harness 在 acquire → start → (call) → stop → release → lease.close() 的整个窗口持有 lease。

**内置实现**

|  |  |  |
| --- | --- | --- |
| 实现 | 后端 | 机制 |
| NoopSandboxExecutionGuard | \- | 默认，永远立即放行 |
| RedisSandboxExecutionGuard | Redis | SET NX PX 抢锁 + Lua 释放 |
| JdbcSandboxExecutionGuard | MySQL | GET_LOCK() 分布式锁 |
| PostgresSandboxExecutionGuard | PostgreSQL | advisory lock |

```
// 推荐：用 distributedStore 一行搞定
DistributedStore store = RedisDistributedStore.fromJedis(jedis);
HarnessAgent.builder()
    .distributedStore(store)    // 自动注入 stateStore + snapshotSpec + executionGuard
    .filesystem(new DockerFilesystemSpec()
        .image("ubuntu:24.04")
        .isolationScope(IsolationScope.USER))
    .build();

// 自定义锁参数
.filesystem(new DockerFilesystemSpec()
    .image("ubuntu:24.04")
    .isolationScope(IsolationScope.USER)
    .executionGuard(RedisSandboxExecutionGuard.builder(jedis)
        .leaseTtl(Duration.ofMinutes(30)).build()))
Plain Text
```

### Demo

```
package cn.hollis.llm.llmentor.agentscope2.demo.sandbox;
import io.agentscope.extensions.model.dashscope.DashScopeChatModel;
import io.agentscope.harness.agent.HarnessAgent;
import io.agentscope.core.agent.RuntimeContext;
import io.agentscope.harness.agent.IsolationScope;
import io.agentscope.harness.agent.sandbox.impl.docker.DockerFilesystemSpec;
import io.agentscope.core.message.UserMessage;
import io.agentscope.core.event.*;
import io.agentscope.harness.agent.sandbox.snapshot.LocalSnapshotSpec;

import java.io.File;
import java.nio.file.*;

public class SandboxAgentDemo {
    public static void main(String[] args) throws Exception {
        Path workspace = Path.of("hello-sandbox-demo");
        Path snapshotDir = workspace.resolve("sandbox-snapshots");
        Files.createDirectories(snapshotDir);
        System.setProperty(
                "agentscope.state.home", workspace.resolve("state").toAbsolutePath().toString());

        HarnessAgent agent =
                HarnessAgent.builder()
                        .name("hello-sandbox-agent")
                        .sysPrompt("You are a helpful assistant working inside a Docker sandbox.")
                        .model(
                                DashScopeChatModel.builder()
                                        .apiKey("sk-3d28eae05209445f99ddae41857e393d")
                                        .modelName("qwen-max")
                                        .build())
                        .workspace(workspace)
                        .filesystem(
                                new DockerFilesystemSpec()
                                        .image("ubuntu:latest")
                                        .isolationScope(IsolationScope.USER)
                                        .snapshotSpec(new LocalSnapshotSpec(snapshotDir)))
                        .build();

        RuntimeContext ctx = RuntimeContext.builder().userId("demo").sessionId("demo-s1").build();

        // ── Call 1: create hello.txt inside sandbox container ──────────────
        System.out.println("── Call 1: LLM 在容器 A 中创建 hello.txt 并 cat ──\n");
        call(
                agent,
                ctx,
                "请分两步操作：第一步，在当前工作目录创建 hello.txt，内容为 hi；" + "第二步，等文件创建成功后，执行 cat hello.txt 验证文件内容。");

        // ── Inspect: container destroyed, snapshot persisted on the host ───
        System.out.println("\n── Call 1 结束：容器 A 已销毁，宿主机快照目录内容 ──");
        File[] snapshots = snapshotDir.toFile().listFiles();
        if (snapshots == null || snapshots.length == 0) {
            System.out.println("  (no snapshot files — persistence failed!)");
        } else {
            for (File f : snapshots) {
                System.out.printf("  %s (%d bytes)%n", f.getName(), f.length());
            }
        }
        System.out.println("  (inspect with: tar -tvf hello-sandbox-demo/sandbox-snapshots/*.tar)");

        // ── Call 2: brand-new container, file restored from snapshot ───────
        System.out.println("\n── Call 2: 全新容器 B，验证 hello.txt 从快照恢复 ──\n");
        call(agent, ctx, "请执行 cat hello.txt 并原样告诉我文件内容。如果文件不存在，请明确回答\"文件不存在\"。");

        System.out.println("\n" + "=".repeat(60));
        System.out.println("Done. Call 2 answered from a brand-new container hydrated");
        System.out.println("from the snapshot taken after Call 1 — the sandbox works.");
        System.out.println("=".repeat(60));
    }

    private static void call(HarnessAgent agent, RuntimeContext ctx, String prompt) {
        System.out.print("Agent: ");
        agent.streamEvents(new UserMessage(prompt), ctx)
                .doOnNext(
                        event -> {
                            if (event instanceof ToolCallStartEvent e) {
                                System.out.printf("%n  [tool] %s%n", e.getToolCallName());
                            } else if (event instanceof TextBlockDeltaEvent e) {
                                System.out.print(e.getDelta());
                            }
                        })
                .blockLast();
        System.out.println();
    }
}

Plain Text
```

**预期行为** ：

- Call 1：agent 在沙箱里创建 hello.txt 并 cat。
- Call 2：同一个 userId 复用沙箱，hello.txt 还在（跨 call 恢复）。

![](https://g.alicdn.com/aone-tb/thoughts-front/images/no-search-result.c0ec38f7.png)

你可以将零散的思绪与文字先整理为草稿

添加子内容
# ：更多大模型学习资源+V备用fee1024
