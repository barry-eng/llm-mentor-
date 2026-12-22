# ✅AgentScope Java 2.0中的知识库

---

## title: ✅AgentScope Java 2.0中的知识库 · 云效 Thoughts · 企业级知识库
url: [https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6ad0ad9e51b144000144563f](https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6ad0ad9e51b144000144563f)
publishedTime:

## ✅AgentScope Java 2.0中的知识库

在ASJ 1.0中，知识库是通过 `ReActAgent.builder()..knowledge()` 的方式集成进来的，但是在ASJ 2.0中，已经彻底把这条路给废弃掉了，取而代之的是两种新的知识库实现方式。（我认为大可不必这么极端。。。现在的RAG能力是真的渣。）

## HarnessAgent 的工作区静态知识

HarnessAgent 的 workspace 下有一个 `knowledge/` 目录（ `WorkspaceConstants.KNOWLEDGE_DIR = "knowledge"` ），其中：

- `knowledge/KNOWLEDGE.md` ：核心领域知识文档；
- 目录下其它文件（pdf、md、数据文件……）：作为知识资产存放。

注入机制由 `WorkspaceContextMiddleware` 完成，每次 `call()` 都执行：

```
readKnowledgeMd(rc)  # 读 knowledge/KNOWLEDGE.md
    ↓
buildKnowledgeBlock(rc, content, ws)  # KNOWLEDGE.md 全文 + "Knowledge files:" 相对路径索引列表
    ↓
buildLoadedContextSection(...)         # 包进 <loaded_context>
    ↓
  <domain_knowledge_context>
    ...KNOWLEDGE.md 内容...
    Knowledge files:
    - knowledge/spec-v2.pdf
    - knowledge/faq.md
  </domain_knowledge_context>
Plain Text
```

配套的系统提示（ `## Domain Knowledge` 段）明确告诉模型： `<domain_knowledge_context>` 是知识导航地图——[KNOWLEDGE.md](http://knowledge.md/) 已全文注入， `Knowledge files:` 清单是目录索引，需要细看哪个文件就用文件工具去读。

几个要点：

- **无检索、无筛选** ：[KNOWLEDGE.md](http://knowledge.md/) 每次全量进提示词（受上下文 token 预算约束，与记忆共享 `maxContextTokens` 默认 8000 的预算体系）；文件清单只是索引，内容不自动注入；
- **多租户安全** ：路径经 `WorkspaceManager` 解析，隔离作用域（USER/SESSION）下每个租户有独立的 knowledge 目录； `listKnowledgeFiles` 是远端 filesystem 与本地磁盘的 **并集** （沙箱/远程部署时两边都能放）；
- **适合放什么** ：领域规则、产品术语表、固定的业务约束——小而稳定的知识。不适合动态大库（那是 RAG 的活）。

## 应用层 RAG

ASJ 2.0 中针对RAG的立场其实一直都没变：框架把"推理-行动循环、工具、权限、持久化"做到极致，而"检索"作为应用业务逻辑的一部分由应用层自行组合。官方示例 **`ApplicationLayerRagExample`** 给出的三步模式：

```
① 检索     应用代码调用任意检索器（向量库、关键词、混合……）
    ↓
② 拼提示   应用代码把检索结果格式化为带上下文的 prompt
    ↓
③ 调 Agent 一个普通的 ReActAgent（无任何 RAG 配置）回答

Plain Text
```

其实就是自己检索知识库，然后拼到提示词中给LLM。

```
package cn.hollis.llm.llmentor.agentscope2.demo;

import io.agentscope.core.ReActAgent;
import io.agentscope.core.event.TextBlockDeltaEvent;
import io.agentscope.core.message.UserMessage;
import io.agentscope.core.model.Model;
import io.agentscope.core.tool.Toolkit;
import io.agentscope.extensions.model.dashscope.DashScopeChatModel;
import io.agentscope.extensions.model.dashscope.formatter.DashScopeChatFormatter;

import java.util.Comparator;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.regex.Pattern;
import java.util.stream.Collectors;

/**
 * 应用层 RAG：检索 → 拼提示 → 普通 ReActAgent。
 * 检索器这里是内存关键词实现（零外部依赖，可直接跑）；生产中替换为
 * 向量库调用即可，prompt 拼装与 agent 调用方式不变。
 */
public class ApplicationLayerRagDemo {

    private record KnowledgeDocument(String id, String content) {}

    private static final List<KnowledgeDocument> DOCUMENTS =
            List.of(
                    new KnowledgeDocument(
                            "refund-policy",
                            "Refunds are available within 30 days of purchase. "
                            + "Annual subscriptions are refunded prorated."),
                    new KnowledgeDocument(
                            "support-hours",
                            "Customer support is available Monday through Friday, "
                            + "09:00 to 18:00 China Standard Time."),
                    new KnowledgeDocument(
                            "security",
                            "Production data is encrypted in transit and at rest. "
                            + "Support staff never request account passwords."));

    public static void main(String[] args) {
        String question =
                "I bought an annual subscription 10 days ago. Can I receive a refund?";

        // ① 应用层检索：这里用关键词，生产换成 embedding + 向量库
        KeywordRetriever retriever = new KeywordRetriever(DOCUMENTS);
        List<KnowledgeDocument> matches = retriever.retrieve(question, 2);
        System.out.println("Question: " + question);
        System.out.println(
                "Retrieved: " + matches.stream().map(KnowledgeDocument::id).toList());
        System.out.println("\nAnswer: ");

        Model model = DashScopeChatModel.builder()
                .apiKey("sk-078848c8764344caa581bdca22497c52")
                .modelName("qwen-plus")
                .stream(true)
                .formatter(new DashScopeChatFormatter())
                .build();

        // ③ 普通 Agent——没有任何 RAG 配置
        ReActAgent agent =
                ReActAgent.builder()
                        .name("SupportAssistant")
                        .sysPrompt(
                                "You are a customer-support assistant. Answer only with the "
                                + "retrieved context. If it does not contain the "
                                + "answer, say that you do not know.")
                        .model(model)
                        .toolkit(new Toolkit())
                        .build();

        // ② 把检索结果拼进 prompt，随消息一起发给 agent
        agent.streamEvents(new UserMessage(buildRagPrompt(question, matches)))
                .doOnNext(
                        event -> {
                            if (event instanceof TextBlockDeltaEvent textDelta) {
                                System.out.print(textDelta.getDelta());
                            }
                        })
                // ⚠️ .blockLast() 仅因这里是 main() 方法才允许；业务代码请保持响应式
                .blockLast();
        System.out.println();
    }

    /** ② 检索结果 → 带上下文的 prompt。 */
    private static String buildRagPrompt(
            String question, List<KnowledgeDocument> matches) {
        String context =
                matches.isEmpty()
                        ? "(No relevant documents were retrieved.)"
                        : matches.stream()
                        .map(d -> "[" + d.id() + "]\n" + d.content())
                        .collect(Collectors.joining("\n\n"));
        return """
        Retrieved context:
        %s

        User question:
        %s
        """
                .formatted(context, question);
    }

    /** ① 极简应用侧检索器：小写分词 + 词元命中计数。 */
    private static final class KeywordRetriever {
        private static final Pattern TOKEN_SPLITTER = Pattern.compile("[^a-z0-9]+");

        private final List<KnowledgeDocument> documents;

        private KeywordRetriever(List<KnowledgeDocument> documents) {
            this.documents = List.copyOf(documents);
        }

        private List<KnowledgeDocument> retrieve(String query, int limit) {
            Set<String> queryTerms = terms(query);
            return documents.stream()
                    .map(d -> Map.entry(d, score(queryTerms, d.content())))
                    .filter(e -> e.getValue() > 0)
                    .sorted(
                            Map.Entry.<KnowledgeDocument, Integer>comparingByValue(
                                            Comparator.reverseOrder())
                                    .thenComparing(e -> e.getKey().id()))
                    .limit(limit)
                    .map(Map.Entry::getKey)
                    .toList();
        }

        private static int score(Set<String> queryTerms, String document) {
            Set<String> documentTerms = terms(document);
            return (int) queryTerms.stream().filter(documentTerms::contains).count();
        }

        private static Set<String> terms(String text) {
            return TOKEN_SPLITTER
                    .splitAsStream(text.toLowerCase(Locale.ROOT))
                    .filter(term -> term.length() > 2)
                    .collect(Collectors.toUnmodifiableSet());
        }
    }
}

Plain Text
```

![](https://g.alicdn.com/aone-tb/thoughts-front/images/no-search-result.c0ec38f7.png)

你可以将零散的思绪与文字先整理为草稿

添加子内容
# ：更多大模型学习资源+V备用fee1024
