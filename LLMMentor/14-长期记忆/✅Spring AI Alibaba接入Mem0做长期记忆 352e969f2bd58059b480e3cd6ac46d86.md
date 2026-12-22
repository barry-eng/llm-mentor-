# ✅Spring AI Alibaba接入Mem0做长期记忆

---

## title: ✅Spring AI Alibaba接入Mem0做长期记忆 · 云效 Thoughts · 企业级知识库
url: [https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/697f23f8d31fed0001064412](https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/697f23f8d31fed0001064412)
publishedTime: undefined

长期记忆✅Spring AI Alibaba接入Mem0做长期记忆

已同步

[](https://tcs-devops.aliyuncs.com/thumbnail/1134ecb98bdf9afea315a02b66edaab4fd4b/w/100/h/100)

提醒复制文档链接

收藏

## ✅Spring AI Alibaba接入Mem0做长期记忆

在讲Spring AI如何接入mem0之前，先介绍一个Mem0的REST Api Server。

### REST Api Server

Mem0 的 REST API Server 是其核心组件之一，提供了标准化的 HTTP 接口，方便开发者将 Mem0 集成到各种应用中，而无需直接操作底层向量数据库或记忆逻辑。

有了它之后，我们可以通过HTTP接口的方式访问本地的mem0的python代码。这样代码中就可以更好的集成他来做长期记忆了，如：

```bash
curl -X POST http://localhost:8000/memories \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [
      {"role": "user", "content": "I im a JAVA programmer."}
    ],
    "user_id": "Hollis666"
  }'
```

Mem0 REST API Server 的主要功能

**添加用户记忆**

- 允许客户端向指定用户的记忆库中添加新的记忆条目。
- 支持自动向量化（embedding）和存储到向量数据库（如 Qdrant、Chroma 等）。
- 示例端点：`POST /memories`

**检索相关记忆**

- 根据查询内容（如当前对话上下文）从用户记忆中检索最相关的记忆片段。
- 基于语义相似度进行向量搜索。
- 示例端点：`GET /memories?user_id=xxx&query=...`

**获取全部记忆**

- 返回某个用户的所有记忆（可用于调试或管理）。
- 示例端点：`GET /memories?user_id=xxx`

**删除记忆**

- 支持按 ID 或条件删除特定记忆。
- 示例端点：`DELETE /memories/{memory_id}`

**重置用户记忆**

- 清空某个用户的所有记忆。
- 示例端点：`DELETE /memories?user_id=xxx`

这个server的代码实现在这里：[https://github.com/mem0ai/mem0/tree/main/server](https://github.com/mem0ai/mem0/tree/main/server)

介绍文档在这里：[https://docs.mem0.ai/open-source/features/rest-api](https://docs.mem0.ai/open-source/features/rest-api)

有了这个东西之后，就是的我们在一个Java应用中使用mem0更加简单了。完全可以通过http方式和他交互。

这个server大家如果感兴趣的话可以看一下他的docker-compose的文件，里面列出了他需要依赖的东西。包括postgres、neo4j等，可以一起都部署起来。（但是我们后面在使用的时候，不会用他的这个文件直接部署，因为他有很多默认配置我们需要改，比如模型我们不用OpenAI的，而是用开源的）。

### Spring AI Alibaba对长期记忆的支持

Spring AI 本身（截止2026.1.2日）对长期记忆支持的并不好，虽然他提供了很多基于mysql、redis等的持久化记忆，但是本质上还是上下文记忆，并不算长期记忆。而Spring AI Alibaba对于长期记忆的支持是有的，他支持的就是我们前面介绍过的mem0

在Spring ai alibaba的官方扩展中（[https://github.com/spring-ai-alibaba/spring-ai-extensions](https://github.com/spring-ai-alibaba/spring-ai-extensions) ），有提到关于长期记忆的支持：

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1767328630276-d6fe77ad-513b-4be9-9fb8-8c11aa14709e.png)

### Mem0 REST Api Server 部署

前面我们不是提到过一个能把mem0暴露成一个REST Api的方案么，mem0官方提供了一个docker-compose可以快速实现这个功能，但是我们不直接用官方的，因为我们需要调整很多配置。

所以**就用下面我提供的这套**，他的内容（文件列表）和官方提供的差不多，但是内容我做了一些调整，比如我们在main.py中定义了DEFAULT\_CONFIG，用来做自定义配置，并且可以直接用百炼上面的模型。

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1767423227475-2aca711c-67e1-46a4-85bf-0be7b6ed9be9.png)

把这个压缩包下载后解压，然后按照以下步骤操作：

[mem0 .zip](%E2%9C%85Spring%20AI%20Alibaba%E6%8E%A5%E5%85%A5Mem0%E5%81%9A%E9%95%BF%E6%9C%9F%E8%AE%B0%E5%BF%86/mem0_.zip)

1、复制一份.env文件

```
cp ./.env.example .env

```

2、修改.env文件内容，改成你自己的配置

```
OPENAI_API_KEY=<你的API Key> 

-- 其他的都不用动。
```

3、docker compose 运行

```
docker compose up
```

运行后会把mem0需要用到的依赖，比如postgresql，pgvector、neo4j等都部署起来，然后暴露出http服务。

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1767333889643-697479c3-10a2-4686-b60d-95bcf6d15beb.png)

启动成功后，可以通过http://localhost:8888/docs 访问。

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1767337676718-ed8a0524-ac0b-4cd1-ac57-5405647e702e.png)

### 验证Mem0 REST Api Server

部署好Mem0 REST Api Server之后，我们尝试用HTTP方式调用。

1、初始化Mem0

在进行记忆的CRUD调用之前，需要调一下/configure方法，做初始化，这里会把上面我们的配置信息进行初始化。如果这一步没做的话，那么后续的操作会报错，比如add提示：`AttributeError: 'NoneType' object has no attribute 'add'`

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1767338523806-7822b13f-4e02-4c24-8643-ce3632f5bf8a.png)

2、记忆存储

调用/memories方法，通过上面的notebook可以这样发起请求：

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1767338638769-16cb73de-8efc-41fa-a32a-096f49505283.png)

或者通过curl也可以：

```bash
curl -X 'POST' \
  'http://localhost:8888/memories' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{
  "messages": [
    {
      "role": "user",
      "content": "Hi, I'\''m Hollis. I love Coding and Gaming."
    },
    {
      "role": "assistant",
      "content": "Hey Hollis! I'\''ll remember your interests."
    }
  ],
  "user_id": "Hollis678"
}'
```

得到结果如下，表示记忆保存成功：

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1767338703528-3c718786-fef6-4f05-bc21-9a1866822253.png)

4、记忆查询

通过/memories也可以做查询，发送GET请求，同时传入userId就行了。如：

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1767338797095-77588906-7c5f-4f7b-a607-e1f27c476e8f.png)

即：

```bash
curl -X 'GET' \
  'http://localhost:8888/memories?user_id=Hollis678' \
  -H 'accept: application/json'
```

得到结果如下：

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1767338826868-c8aa0208-6a9b-4f27-be2f-55ac9693c786.png)

4、其他操作

另外，还有一些其他操作，比如删除记忆、更新记忆、记忆历史等等，这些就不一一介绍了。

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1767338848008-1ed24b95-fb92-4907-8247-92dd13b8bff2.png)

### Spring AI Alibaba集成Mem0

上面我们部署好了一个Mem0 REST Api Server之后，已经可以通过HTTP的方式来做记忆的CRUD了，那么。接下来我们在Spring AI应用中集成Mem0做记忆。

**（关于Spring AI Alibaba如何集成Mem0，并没有详细的文档介绍，在我写这篇文档的时候，官方和开源社区都没有这方面的分享，文中内容都是我自己研究的，至于如何研究出来的，大家可以看视频，这部分的视频我会介绍当拿到一个starter之后，自己研究如何使用它）**

1、增加依赖

Spring AI Alibaba提供了一个starter，可以帮我们快速集成mem0，即spring-ai-alibaba-starter-memory-mem0。

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1767339481910-c7740def-5b24-45b2-991d-471d2587f898.png)

在spring-ai-alibaba-starter-memory-mem0中， 我们先看下Mem0ServiceClient：

比如这里面的addMemory方法。

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1767339257915-80e4f519-6dc8-4e18-912b-bba8319c725a.png)

熟悉不，这不就是通过WebClient发送了一个post请求，调用的就是前面我们自己调用的/memories接口么？

所以，这个starter的主要作用就是我们把http的细节包装了，更方便我们在Java代码中做调用。

在这个jar包中，还有一个东西，想必大家一看名字就会觉得很熟悉了，那就是Mem0ChatMemoryAdvisor，我们在前面介绍Spring AI的Advisor机制的时候介绍过了，而Mem0ChatMemoryAdvisor也是继承了BaseAdvisor的，所以我们直接拿他来用。把他注册到ChatClient中作为一个advisor就行了。

这里先按下不表。我们在介绍一个starter，那就是spring-ai-alibaba-starter-memory-long，这个是我在搜资料的时候无意间发现的一个starter，这个starter有两个依赖，一个就是前面我们介绍过的spring-ai-alibaba-starter-memory-mem0，还有一个是spring-ai-alibaba-autoconfigure-memory-long

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1767339683730-3e4910ca-80a4-4f6a-abc9-d000b506e142.png)

而这个spring-ai-alibaba-autoconfigure-memory-long，里面有一些配置和初始化的东西，代码很简单：

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1767339717962-9b6c0468-a5b8-4114-97fb-008820433fd3.png)

其实总结下就是干了几个事儿：

1、创建一个Mem0ServiceClient，并且调用他的configure方法。（这个configure方法就是前面我们说过的那个要在使用mem0前做一次初始化的那个方法）

2、可以通过自定义配置，来替代mem0的配置。（实现方式很简单，就是从配置文件读出配置，然后传给/configure方法，在Mem0的那个main.py中，其实也是先读传入的配置，没有的话再用默认的）

所以，到重点了，想要在spring ai中接入mem0做长期记忆，先增加依赖：

```xml
<dependency>
    <groupId>com.alibaba.cloud.ai</groupId>
    <artifactId>spring-ai-alibaba-starter-memory-long</artifactId>
    <version>1.1.0.0-M5</version>
</dependency>
```

2、增加配置项

如果，你的mem0想要使用自定义配置，可以通过配置文件修改，在application.yml中作如下修改：

```yaml
spring:
  ai:
    alibaba:
      mem0:
        client:
          base-url: http://127.0.0.1:8888
          timeout-seconds: 120
        server:
          version: v1.0.0
          vector-store:
            provider: pgvector
            config:
              host: postgres
              port: 5432
              dbname: postgres
              user: postgres
              password: postgres
              collection-name: memories
          graph-store:
            provider: neo4j
            config:
              url: bolt://neo4j:7687
              username: neo4j
              password: mem0graph
          llm:
            provider: openai
            config:
              api-key: <你自己的KEY>
              temperature: 0.2
              model: deepseek-v3
              openai-base-url: https://dashscope.aliyuncs.com/compatible-mode/v1
          embedder:
            provider: openai
            config:
              api-key: <你自己的KEY>
              model: text-embedding-v4
              openai-base-url: https://dashscope.aliyuncs.com/compatible-mode/v1
```

这里面的配置修改后，就可以覆盖掉前面我们在启动mem0的时候，在.env文件中设置的内容。原因在main.py中代码就是这么写的：

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1767339984814-85f238a0-6f92-4a00-b023-04ab4c40ba67.png)

当然。如果不想改配置，可以最小化配置，只配置以下内容就行了：

```yaml
alibaba:
  mem0:
    client:
      base-url: http://127.0.0.1:8888
      timeout-seconds: 120
    server:
      version: v1.0.0
```

3、给ChatClient增加长期记忆

```python
import com.alibaba.cloud.ai.memory.mem0.advisor.Mem0ChatMemoryAdvisor;
import org.springframework.ai.chat.client.ChatClient;
import org.springframework.ai.openai.OpenAiChatModel;
import org.springframework.ai.vectorstore.VectorStore;
import org.springframework.beans.factory.InitializingBean;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.Map;

import static com.alibaba.cloud.ai.memory.mem0.advisor.Mem0ChatMemoryAdvisor.USER_ID;

@RestController
@RequestMapping("/longTermMemory")
public class LongTermMemoryController implements InitializingBean {

    @Autowired
    private OpenAiChatModel chatModel;

    private ChatClient chatClient;

    @Autowired
    private VectorStore mem0MemoryStore;

    @RequestMapping("/chat")
    public String chat(String message, String userId) {
        return chatClient.prompt(message)
                .advisors(
                        req -> req.params(Map.of(USER_ID, userId))
                )
                .call().content();
    }

    @Override
    public void afterPropertiesSet() throws Exception {
        Mem0ChatMemoryAdvisor mem0ChatMemoryAdvisor = Mem0ChatMemoryAdvisor.builder(mem0MemoryStore).build();
        this.chatClient = ChatClient.builder(chatModel)
                .defaultAdvisors(mem0ChatMemoryAdvisor)
                .build();
    }
}
```

有几个关键点：

1、创建一个Mem0ChatMemoryAdvisor，并且把mem0MemoryStore传入进去。

2、创建chatClient的时候，需要把Mem0ChatMemoryAdvisor作为advisor配置进去。

3、使用chatClient对话的时候，参数中增加一个user\_id

接着启动应用，进行第一轮对话：

/longTermMemory/chat?userId=hollis666&message=我元旦去了三亚

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1767341324905-88548ee3-58ac-4b9c-bd6a-b3c08f580fd0.png)

这时候如果看日志的话，其实也能看到以下内容：

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1767341360544-9e0ed405-7e59-47fb-8cdb-b17bd65279d5.png)

说明了什么，说明在模型调用前，先去mem0中查询了记忆，并且LLM返回后把结果也放到mem0中了。

这时候，我们把应用停掉，重新启动。因为是长期记忆，所以记忆不会丢。

重启后，我做第二轮对话，看他是否记得之前的内容。

/longTermMemory/chat?userId=hollis666&message=我元旦去哪里了？

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1767341508204-901aab03-422a-44d1-a4ed-2693eb65ae74.png)

日志如下：

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1767341520643-412d8601-0536-4080-8c14-3ee21ba6a0d4.png)

在增加几轮对话：

/longTermMemory/chat?userId=hollis666&message=冬天的时候，我一般旅行会考虑哪个城市？

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1767341638787-c73ccb46-ba47-4731-98c0-5a877dac83c7.png)
# ：更多大模型学习资源+V备用fee1024
