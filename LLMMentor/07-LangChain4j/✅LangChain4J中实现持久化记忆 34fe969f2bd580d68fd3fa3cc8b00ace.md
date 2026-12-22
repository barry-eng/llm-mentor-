# ✅LangChain4J中实现持久化记忆

# title: ✅LangChain4J中实现持久化记忆 · 云效 Thoughts · 企业级知识库
url: [https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6982e63c51b14400012ffdda](https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6982e63c51b14400012ffdda)
publishedTime: undefined

## ✅LangChain4J中实现持久化记忆

我们之前也介绍过LangChain4j中的记忆，但是也是介绍的基于内存短期记忆，利用LangChain4j也能做持久化的记忆，但是官方没给现成的实现，只能靠我们自己实现。

在LangChain4j中，有一个内置的ChatMemoryStore接口，可以用它来扩展实现内存记忆。

这个接口中定义了删、改、查等接口：

```html
public interface ChatMemoryStore {

    List<ChatMessage> getMessages(Object memoryId);

   
    void updateMessages(Object memoryId, List<ChatMessage> messages);

    void deleteMessages(Object memoryId);
}

```

有了它之后，就可以自己扩展，使用MySQL或者Redis等其他数据库来做保存了。如：

```tsx
@Component
public class RedisChatMemoryStore implements ChatMemoryStore {

    private final RedisTemplate<String, String> redisTemplate;

    public RedisChatMemoryStore(RedisTemplate<String, String> redisTemplate) {
        this.redisTemplate = redisTemplate;
    }

    @Override
    public List<ChatMessage> getMessages(Object memoryId) {
        String key = buildKey(memoryId);
        String json = redisTemplate.opsForValue().get(key);

        if (json == null || json.isEmpty()) {
            return Collections.emptyList();
        }

        return ChatMessageDeserializer.messagesFromJson(json);
    }

    @Override
    public void updateMessages(Object memoryId, List<ChatMessage> messages) {
        String key = buildKey(memoryId);
        String json = ChatMessageSerializer.messagesToJson(messages);
        redisTemplate.opsForValue().set(key, json);
    }

    @Override
    public void deleteMessages(Object memoryId) {
        redisTemplate.delete(buildKey(memoryId));
    }

    private String buildKey(Object memoryId) {
        return "langchain4j:chat-memory:" + memoryId;
    }
}﻿Plain Text
```

使用方法同样是构造一个MessageWindowChatMemory，把这个RedisChatMemoryStore设置进去就行了。和Spring AI差不多。（应该是Spring AI参考了LangChain4j，只不过自己做了些实现的扩展，更好用了）

```jsx
langChainMemoryAiService = AiServices.builder(LangChainMemoryAiService.class)
                .chatModel(chatModel)
                .chatMemoryProvider(memoryId -> MessageWindowChatMemory.builder().id(memoryId).maxMessages(10).chatMemoryStore(redisChatMemoryStore).build())
                .build();﻿Plain Text
```
# ：更多大模型学习资源+V备用fee1024
