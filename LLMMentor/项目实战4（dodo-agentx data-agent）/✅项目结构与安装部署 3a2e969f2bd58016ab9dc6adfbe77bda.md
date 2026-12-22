# ✅项目结构与安装部署

---

## title: ✅项目结构与安装部署 · 云效 Thoughts · 企业级知识库
url: [https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6a54c694c71a89000174635f](https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6a54c694c71a89000174635f)
publishedTime:

## ✅项目结构与安装部署

## 项目结构

```
dodo-agentx/
├── docs/                              # 项目文档
├── skills/                            # Skills 技能定义（SKILL.md）
│   ├── data-analysis/                 #   数据分析技能
│   ├── skill-creator/                 #   技能创建技能
│   └── 域名创意生成器/                 #  域名生成技能
├── sql/                               # 数据库建表脚本
└── src/main/
    ├── java/cn/hollis/llm/mentor/agentx/
    │   ├── DodoAgentxApplication.java # Spring Boot 启动类
    │   ├── DodoAgent.java             # ★ 统一智能体入口
    │   ├── common/                    # 通用工具（统一响应 R 等）
    │   ├── config/                    # 配置类
    │   │   ├── AgentxMcpConfig      # MCP 客户端（Tavily + mcp-echarts）
    │   │   ├── MinioConfig            #   MinIO 文件存储
    │   │   ├── MySqlConfig            #   MySQL 主数据源
    │   │   ├── PgVectorConfig         #   PgVector 向量数据源
    │   │   ├── SemanticMemoryConfig   #   语义长期记忆
    │   │   └── MybatisPlusConfig      #   MyBatis-Plus
    │   ├── controller/                # REST 接口
    │   │   ├── AgentController        # /agent/stream（流式对话）
    │   │   ├── SessionController      #   会话列表 / 详情 / 删除
    │   │   ├── FileController         #   文件上传 / 预览 / 删除
    │   │   └── SkillController        #   Skills 列表 / 上传 / 启停
    │   ├── domain/                    # 实体、DTO、VO
    │   ├── mapper/                    # MyBatis-Plus Mapper
    │   ├── prompt/                    # 系统提示词（SystemPrompt）
    │   ├── service/                   # 业务服务
    │   ├── skill/                     # Skills 管理（SkillManager）
    │   ├── splitter/                  # 文本分割器（大文件 RAG 切分）
    │   ├── tools/                     # ★ 业务工具实现
    │   │   ├── AnalyzeFileTool        #   文件加载
    │   │   ├── TimeTool               #   当前时间
    │   │   ├── ListTablesTool         #   数据库表列表
    │   │   ├── DescribeTablesTool     #   表结构详情
    │   │   ├── ValidateSqlTool        #   SQL 安全校验
    │   │   ├── ExecuteSqlTool         #   SQL 执行（只读）
    │   │   └── LookupGlossaryTool     #   业务术语查询
    │   └── utils/                     # 工具类
    └── resources/
        ├── application-example.yml    # 配置模板（application.yml）
        └── schema/                    # 数据库表结构字典（YAML）
Plain Text
```

和 dodo-agent 相比，最明显的变化是原来 FileReactAgent、WebSearchReactAgent、SkillsReactAgent 各自带着一份完整的 ReAct 循环代码，现在统一到 `DodoAgent.java` 一个类里。业务工具集中在 `tools/` 和 `skills/` 目录下。

## 核心入口 DodoAgent

`DodoAgent.java` 是整个项目的智能体入口，核心是 `buildReactAgent()` 方法：根据请求参数动态构建一个 ReactAgent：

![image.png](%E2%9C%85%E9%A1%B9%E7%9B%AE%E7%BB%93%E6%9E%84%E4%B8%8E%E5%AE%89%E8%A3%85%E9%83%A8%E7%BD%B2/image.png)

这里有一个关键设计， **工具三层动态装载** ：

|  |  |  |
| --- | --- | --- |
| 层级 | 包含工具 | 装载时机 |
| **常驻工具** | TodoWrite、Bash、FileSystem、Grep、currentTime、SkillsTool | 每次请求都加载 |
| **条件工具** | Tavily 联网搜索、analyzeFile 文件加载 | 根据请求参数动态注入（online 开关 / 是否有文件上传） |
| **延迟工具** | listTables、describeTables、validateSql、executeSql、lookupGlossary、mcp-echarts | LLM 通过 `tool_search` 按需发现，不常驻上下文 |

这个设计解决了：大量工具长期占用上下文的问题，后续会专门展开讲。现在只需要知道：DodoAgent 把所有装配逻辑集中在一个方法里，一看就知道这个 Agent 挂了哪些能力。

## 安装部署

### 环境准备

|  |  |  |
| --- | --- | --- |
| 组件 | 版本要求 | 说明 |
| JDK | 21 | 必需 |
| Maven | 3.9+ | 必需 |
| MySQL | 8.0+ | 主数据源（会话、文件、Skill 记录等） |
| PostgreSQL + pgvector | 15+ / 0.5.0+ | 向量检索（大文件 RAG + 语义记忆） |
| Redis | 6+ | 数据库 Schema 缓存 |
| MinIO | latest | 文件存储 + 图表图床上传 |
| Node.js | 18+ | 运行 mcp-echarts 图表服务 |

### 编译安装 spring-ai-agentx

dodo-agentx 依赖框架 spring-ai-agentx，需要先克隆到本地编译安装：

```
git clone <https://github.com/bigchuidw3/spring-ai-agentx.git>

cd spring-ai-agentx

mvn clean install -DskipTests
Shell
```

### 初始化数据库

在 MySQL 中创建数据库：

```
CREATE DATABASE dodo_agentx DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;
Shell
```

导入项目自带的 SQL 脚本：

```
mysql -u root -p dodo_agentx < sql/dodo_agentx.sql
Shell
```

SQL 文件包含两类表：

- `agentx_` **开头** ：项目自身业务表（会话、文件、Skill 记录、Trace 审计等）
- **sakila 库** ：MySQL 官方示例库（DVD 影碟租赁店业务），作为数据分析 Agent 的示例数据

你可以把 sakila 换成自己的业务库，配合 `resources/schema/` 下的 `Yaml` 字典文件改造，就是一个你自己的业务数据分析 Agent。

### 启动外部依赖

**MinIO** ：按你的环境启动即可，确认能访问 UI 控制台页面。

**mcp-echarts** （图表生成服务）：

```
npm install -g @mcp-echarts/server

# 推荐 streamable http 模式（stdio 在并发场景下会报错）
cmd /c "set MINIO_ENDPOINT=<your-minio-host>&& set MINIO_PORT=<port>&& set MINIO_ACCESS_KEY=<key>&& set MINIO_SECRET_KEY=<secret>&& set MINIO_BUCKET_NAME=dodo-agentx-files&& mcp-echarts -t streamable"
Shell
```

启动后监听 `http://localhost:3033/mcp` 。

**Tavily** （联网搜索）：不需要本地启动进程，dodo-agentx 启动时直接连接远程服务 `https://mcp.tavily.com/mcp/` ，只需要到 [tavily.com](http://tavily.com/) 申请 API Key。

### 修改配置文件

仓库不提交真实配置（含 API Key、数据库密码），只提供模板：

```
cp src/main/resources/application-example.yml src/main/resources/application.yml
Shell
```

编辑 `application.yml` ，把以下占位符替换成你自己的值：

|  |  |
| --- | --- |
| 配置项 | 说明 |
| `spring.datasource.` `url/` `username/password` | MySQL 地址/账号/密码 |
| `spring.data.redis.host/port/` `password` | Redis 地址/端口/密码 |
| `spring.ai.deepseek.api-key` | **DeepSeek V4 API Key（主模型）** |
| `spring.ai.openai.api-key` | 阿里云 DashScope API Key（多模态/Embedding） |
| `skills.directory` | 你本地的 skills 目录绝对路径 |
| `minio.endpoint/access-key/secret-key` | MinIO 地址和凭证 |
| `embeddings.store.host/user/password` | PgVector 地址和凭证 |
| `tavily.api-key` | Tavily API Key 每个月有大量免费额度 |

**关于主模型** ：可以用任何兼容 OpenAI 接口的模型，框架层面 spring-ai-agentx 目前测试过 MiniMax、Qwen、DeepSeek、GLM 等主流国产模型。ChatModel 的初始化由调用方自己决定，框架不绑定模型。

dodo-agentx 选用的是 DeepSeek V4 系列模型。这个模型有个兼容性的问题，原因是它的入参做了强校验，开启 tool_call 时要求必须携带上轮的 `reasoning_content` ，否则 HTTP 400。Spring AI 原生的 `DeepSeekChatModel` 没处理这个兼容，所以 agentx 封装了 `DeepSeekV4ChatModel` 来解决。 `DodoAgent` 的 `buildChatModel()` 里已经处理好了，配好 API Key 就行。选这个模型来讲解，也能顺便看看这类兼容性问题怎么解决。如果你想换成 Qwen DashScope 全套，改 `buildChatModel()` 换成对应的 ChatModel 即可。

### 启动 & 访问

```
mvn spring-boot:run
Shell
```

启动成功后访问：[http://localhost:8889/](http://localhost:8889/)

![](https://cdn.nlark.com/yuque/0/2026/png/38485174/1783834469458-80d486b9-3baa-4fad-9d74-0f33f24b23f0.png)

![](https://g.alicdn.com/aone-tb/thoughts-front/images/no-search-result.c0ec38f7.png)

你可以将零散的思绪与文字先整理为草稿
# ：更多大模型学习资源+V备用fee1024
