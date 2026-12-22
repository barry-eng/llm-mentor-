# ✅AgentScope Java 2.0中的Filesystem

---

## title: ✅AgentScope Java 2.0中的Filesystem · 云效 Thoughts · 企业级知识库
url: [https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6a855064c71a890001a15021](https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6a855064c71a890001a15021)
publishedTime:

## ✅AgentScope Java 2.0中的Filesystem

Agent 干活离不开文件：读代码、写报告、改配置、搜日志、跑 shell 命令。一个 naive 的做法是在工具代码里直接写死 java.nio.file.Files，但这样会带来三个硬伤：

1. **部署形态被锁死** 。单机 demo 这么写没问题；但当你要把同一个 agent 部署成 3 个副本做负载均衡时，用户在副本 1 对话产生的 [MEMORY.md](http://memory.md/)（长期记忆），副本 2 上根本读不到。
2. **安全边界不清晰** 。Agent 执行 LLM 生成的 shell 命令是有风险的，直接在宿主机上跑可能毁掉生产环境。
3. **多用户数据互相污染** 。SaaS 场景下 A用户 的记忆文件和 B用户 的记忆文件必须隔离。

AgentScope 2 的做法是把"agent 眼中的工作区"抽象成一个统一接口 AbstractFilesystem。所有文件工具（read_file / write_file / edit_file / grep_files / glob_files / list_files）和可选的 execute（shell 执行）都只依赖这个接口。框架提供三种开箱即用的实现形态， **切换形态不需要改任何 agent 业务代码** ：

|  |  |  |  |
| --- | --- | --- | --- |
| 模式 | 一句话描述 | 有没有 shell | 典型场景 |
| 模式 1 · 共享存储 | 文件主要存本地，长期记忆/技能等关键路径路由到 Redis 等 KV 存储 | **没有** | 多副本部署、记忆共享 |
| 模式 2 · 沙箱 | 文件操作和 shell 全部转发到 Docker/K8s 等隔离容器 | 有（容器内） | 执行不可信代码、保护宿主 |
| 模式 3 · 本地 + shell（默认） | 一切发生在本地磁盘和宿主机 shell | 有（宿主机） | 单机开发、CLI 工具、本地脚本 |

这就是整个 filesystem 子系统的设计目标： **"一套 agent 代码，三种落地形态"** 。

### 最小可运行示例

Harness提供了filesystem方法，可以设置filesystem，支持上面我们说的三种模式：

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1789655675018-8e67a14e-1e64-4a5e-a864-ccdb30950d62.png)

默认情况下，如果不写 filesystem(...)，默认就是模式 3（本地 + shell）：

```
public class FileSystemDemo {
    public static void main(String[] args) throws Exception {
        String apiKey = "sk-fa5d4336bd26444cad9982ab43543bf3";

        Path workspace = Files.createTempDirectory("hollisDemo");

        // 可选：在工作区放一个 AGENTS.md，agent 启动时会读它作为人设/规范文件
        Files.writeString(workspace.resolve("AGENTS.md"),
                "You are a helpful assistant. Keep answers under two sentences.");

        HarnessAgent agent = HarnessAgent.builder()
                .name("demo-agent")
                .model(DashScopeChatModel.builder()
                        .apiKey(apiKey)
                        .modelName("qwen-max")
                        .build())
                .workspace(workspace)
                // .filesystem(...) 省略 = 模式 3：本地 + shell
                .build();

        RuntimeContext ctx = RuntimeContext.builder()
                .userId("Hollis")
                .sessionId("s1")
                .build();

        var reply = agent.call(
                new UserMessage("创建 hello.txt 写入 hi，然后执行 cat hello.txt"), ctx).block();
        System.out.println(reply.getTextContent());
    }
}
Plain Text
```

以上代码，跑起来后，你会看到 agent 依次调用 write_file 和 execute 工具完成指令。此时它操作的就是本地磁盘的 workspace 目录，shell 在宿主机执行。

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1789655691795-4dd7dd44-9a63-4949-8771-56692b3e59ea.png)

最终能得到一个hello.txt：

```
➜  hollisDemo2729295624964121108 tree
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

### AbstractFilesystem 接口

AbstractFilesystem接口定义了 agent 可能用到的全部文件操作：

```
public interface AbstractFilesystem {
    LsResult      ls(RuntimeContext rc, String path);
    ReadResult    read(RuntimeContext rc, String filePath, int offset, int limit);
    WriteResult   write(RuntimeContext rc, String filePath, String content);
    EditResult    edit(RuntimeContext rc, String filePath,
                       String oldString, String newString, boolean replaceAll);
    GrepResult    grep(RuntimeContext rc, String pattern, String path, String glob);
    GlobResult    glob(RuntimeContext rc, String pattern, String path);
    List<FileUploadResponse>   uploadFiles(RuntimeContext rc, List<Map.Entry<String, byte[]>> files);
    List<FileDownloadResponse> downloadFiles(RuntimeContext rc, List<String> paths);
    WriteResult   delete(RuntimeContext rc, String path);
    WriteResult   move(RuntimeContext rc, String fromPath, String toPath);
    boolean       exists(RuntimeContext rc, String path);
}
Plain Text
```

- **RuntimeContext** **是每个操作的第一个参数** 。它携带 userId / sessionId，是实现多租户隔离的通道——同一个 filesystem 实例，凭这两个字段决定本次操作落在哪个命名空间。不在 agent 调用链中时传 RuntimeContext.empty()。
- **返回值都是结果模型而不是抛异常** 。ReadResult / WriteResult / EditResult 等模型类里带 isSuccess() 和 error()，工具层会把错误信息喂回给 LLM，让它自己纠正。
- **接口自带一个静态工具** validatePath()：拒绝 null、空串和.. 路径穿越，各实现类共用。

### 本地 + shell模式

不写 filesystem(...) 时，HarnessAgent 内部会走 LocalFilesystemSpec 的默认配置，效果等价于：

```
new LocalFilesystemSpec().toFilesystem(workspace, namespaceFactory)
Plain Text
```

此时：

- 工作区 = 通过 `.workspace(...)` 传入的目录（默认 `${cwd}/.agentscope/workspace/` ）；
- shell = 宿主机 sh -c <command>（Windows 是 cmd.exe /c），工作目录 = project（默认 ${user.dir}）；
- 读写关系是一个 **两层** ：上层 workspace（读写），下层 project（只读兜底）。

```
HarnessAgent agent = HarnessAgent.builder()
    .name("local-agent")
    .model("dashscope:qwen-plus")
    .workspace(Paths.get(".agentscope/workspace"))
    .filesystem(new LocalFilesystemcd Spec()
        .executeTimeoutSeconds(120)        // shell 命令超时（秒），默认 120
        .maxOutputBytes(100_000)           // 单条命令最大捕获输出，默认 100KB
        .env("MY_VAR", "value")            // 给 shell 注入环境变量
        .inheritEnv(true)                  // 是否继承父进程环境（默认 false）
        .mode(LocalFsMode.ROOTED)          // 路径策略
        .project(Paths.get("/my/project")) // project 根：overlay lower 层 + shell cwd
        .addRoot(Paths.get("/extra/dir"))  // ROOTED 模式下额外放行的目录
        .projectWritable(true))            // 非工作区元数据的写入直达 project
    .build();
Plain Text
```

**路径策略** **LocalFsMode**

Agent 给的绝对路径不是想指哪就指哪，由模式决定：

|  |  |
| --- | --- |
| 模式 | 行为 |
| ROOTED （默认） | 绝对路径必须落在 workspace ∪ project ∪ additionalRoots 之内，否则拒绝；..穿越拒绝 |
| SANDBOXED | 一切锚定 workspace 根；绝对路径和..都拒绝 |
| UNRESTRICTED | 原样放行。仅限测试或完全可信环境 |

### 共享存储（多副本共享记忆）

上面的模式有个问题，三个 pod 各跑一个 agent 实例，每个实例的记忆文件都在各自本地磁盘上。用户请求打到 pod-1 聊的内容，下次负载均衡到 pod-2 就"失忆"了。

共享存储模式的思路： **把需要跨节点同步的路径（记忆、技能、会话记录……）路由到外部 KV 存储，其余路径保持本地** 。

当前支持Redis、MySQL、OSS、pg等存储。

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1789655711423-a567de94-14f2-44d8-b103-92a616916282.png)

拿Redis举例：

```
public class RedisFileSystemDemo {
    public static void main(String[] args) throws Exception {
        String apiKey = "sk-fa5d4336bd26444cad9982ab43543bf3";

        Path workspace = Files.createTempDirectory("hollisDemo");

        RedisClient redisClient = RedisClient.create("127.0.0.1", 6379, "llmentor", "llmentor");

        DistributedStore store =
                RedisDistributedStore.fromJedis(redisClient);

        // 可选：在工作区放一个 AGENTS.md，agent 启动时会读它作为人设/规范文件
        Files.writeString(workspace.resolve("AGENTS.md"),
                "You are a helpful assistant. Keep answers under two sentences.");

        HarnessAgent agent = HarnessAgent.builder()
                .name("demo-agent")
                .model(DashScopeChatModel.builder()
                        .apiKey(apiKey)
                        .modelName("qwen-max")
                        .build())
                .workspace(workspace)
                .distributedStore(store)
                .filesystem(new RemoteFilesystemSpec()
                        .isolationScope(IsolationScope.USER) // 按用户隔离命名空间
                        .anonymousUserId("anonymous")        // 未登录用户的兜底标识
                        .addSharedPrefix("prompts/"))
                .build();

        RuntimeContext ctx = RuntimeContext.builder()
                .userId("Hollis")
                .sessionId("s1")
                .build();

        var reply = agent.call(
                new UserMessage("创建 hello.txt 写入 hi，然后执行 cat hello.txt"), ctx).block();
        System.out.println(reply.getTextContent());
    }
}

Plain Text
```

完整配置项：

|  |  |  |
| --- | --- | --- |
| 方法 | 作用 | 默认 |
| isolationScope(...) | 命名空间隔离维度 | USER |
| anonymousUserId(...) | userId缺失时的兜底标识 | "\_default" |
| addSharedPrefix(...) | 追加路由到 KV 的工作区相对前缀 | 无 |
| workspaceIndex(...) | SQLite 索引，加速远端 ls/glob/grep | 无（全量扫描兜底） |

运行成功后，在Redis上会出现以下数据：

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1789655727926-bf7db3cd-3136-4b58-9a5e-5e3b1e74bae2.png)

这里注意，是不包含AGENT.md和hello.txt的。

- AGENT.md是我通过Files.writeString() 直写本地磁盘的，绕过了 agent 的文件系统层，本地文件只是 overlay 的只读模板兜底层；只有 agent 通过 write/edit 工具动过的文件才会 copy-on-write 到 Redis。
- RemoteFilesystemSpec 模式下 shell 不可用。所以这个 demo 里 “执行 cat hello.txt” 实际没有 shell 工具可用。

**isolationScope**

|  |  |  |  |
| --- | --- | --- | --- |
| Scope | 含义 | 命名空间键 | 典型场景 |
| `SESSION` | 每个 sessionId 独立 | `agents/<agentId>/sessions/<sessionId>/...` | 多用户 SaaS，每段对话完全隔离 |
| `USER` **（默认）** | 同一 `userId` 跨会话共享 | `agents/<agentId>/users/<userId>/...` | 同一用户的多个会话共享长期记忆 |
| `AGENT` | 该 agent 的所有用户/会话共享 | `agents/<agentId>/shared/...` | 公共知识库型 agent |
| `GLOBAL` | 全局共享一份 | `global/...` | 谨慎使用 |

### 沙箱（隔离执行）

因为LLM 生成的命令不可信的，沙箱的方案是把 **所有文件操作和 shell 命令都转发进隔离容器** ，宿主机零接触。框架内置五种沙箱：DockerFilesystemSpec（本机 Docker）、KubernetesFilesystemSpec、E2bFilesystemSpec、DaytonaFilesystemSpec、AgentRunFilesystemSpec（阿里云）。

#### ✅AgentScope Java 2.0中的Sandbox

AgentScope 的 文件系统（Filesystem） 解决了"agent 读写文件"的抽象问题，但默认模式（本地 + shell）下，agent 的命令直接跑在宿主机上。一旦 agent 接收到不可信的输入、或者 LLM 幻觉出 rm

LLMentor

![](https://g.alicdn.com/aone-tb/thoughts-front/images/no-search-result.c0ec38f7.png)

你可以将零散的思绪与文字先整理为草稿

添加子内容
# ：更多大模型学习资源+V备用fee1024
