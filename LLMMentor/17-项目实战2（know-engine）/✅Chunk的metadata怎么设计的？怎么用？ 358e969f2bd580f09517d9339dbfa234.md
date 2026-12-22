# ✅Chunk的metadata怎么设计的？怎么用？

---

## title: Chunk的metadata怎么设计的？怎么用？ · 云效 Thoughts · 企业级知识库
url: [https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/69be4ba451b144000159c394](https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/69be4ba451b144000159c394)
publishedTime: undefined

**Table of Contents**

- [扩展信息](https://www.notion.so/358e969f2bd580fe8866ecd97cb9b54d?p=358e969f2bd580f09517d9339dbfa234&showMoveTo=true#toc-1)
- [数据过滤](https://www.notion.so/358e969f2bd580fe8866ecd97cb9b54d?p=358e969f2bd580f09517d9339dbfa234&showMoveTo=true#toc-2)
- [父子分块](https://www.notion.so/358e969f2bd580fe8866ecd97cb9b54d?p=358e969f2bd580f09517d9339dbfa234&showMoveTo=true#toc-3)
- [权限控制](https://www.notion.so/358e969f2bd580fe8866ecd97cb9b54d?p=358e969f2bd580f09517d9339dbfa234&showMoveTo=true#toc-4)
- [文档引用](https://www.notion.so/358e969f2bd580fe8866ecd97cb9b54d?p=358e969f2bd580f09517d9339dbfa234&showMoveTo=true#toc-5)

## Chunk的metadata怎么设计的？怎么用？

metadata的作用，主要有两方面：

1、记录扩展信息

2、用于数据过滤

### [✅RAG优化技术：元数据过滤 ](../10-RAG/%E2%9C%85RAG%E4%BC%98%E5%8C%96%E6%8A%80%E6%9C%AF%EF%BC%9A%E5%85%83%E6%95%B0%E6%8D%AE%E8%BF%87%E6%BB%A4%20351e969f2bd580748a0cf71ace81de98.md)

以下是我们定义的一个常量类，我们把需要用到的metadata的key都定义进去了。

```java
package cn.hollis.llm.mentor.know.engine.ai.constant;

/**
 * 元数据的键常量
 * @author Hollis
 */
public class MetadataKeyConstant {
    /**
     * 文件名称
     */
    public static final String FILE_NAME = "fileName";

    public static final String DOC_ID = "docId";

    public static final String CHUNK_ID = "chunkId";

    /**
     * 父块ID
     */
    public static final String PARENT_CHUNK_ID = "parentChunkId";

    /**
     * 同级块ID
     */
    public static final String BROTHER_CHUNK_ID = "brotherChunkId";

    public static final String BROTHER_CHUNK_INDEX = "brotherChunkIndex";

    public static final String BROTHER_CHUNK_TOTAL = "brotherChunkTotal";

    /**
     * 头级别
     */
    public static final String HEADER_LEVEL = "headerLevel";

    /**
     * 访问权限
     */
    public static final String ACCESSIBLE_BY = "accessibleBy";

    /**
     * 文件地址
     */
    public static final String URL = "url";

    /**
     * 文件版本
     */
    public static final String VERSION = "version";

    /**
     * 分类
     */
    public static final String CATEGORY = "category";

    /**
     * 摘要
     */
    public static final String SUMMARY = "summary";

    /**
     * 关键字
     */
    public static final String KEYWORDS = "keywords";

    /**
     * 跳过embedding标记，true表示不需要做embedding
     */
    public static final String SKIP_EMBEDDING = "skipEmbedding";
}
```

### 扩展信息

向量数据库中我们需要保存一些，比如文档的名称，文档的地址等信息，这些信息可以用来标记当前分段的归属。

### 数据过滤

### 父子分块

### [✅父子分段的切分和检索逻辑 ](%E2%9C%85%E7%88%B6%E5%AD%90%E5%88%86%E6%AE%B5%E7%9A%84%E5%88%87%E5%88%86%E5%92%8C%E6%A3%80%E7%B4%A2%E9%80%BB%E8%BE%91%20358e969f2bd58083b160c93817103fb4.md)

### 权限控制

[✅文档检索权限体系实现](%E2%9C%85%E6%96%87%E6%A1%A3%E6%A3%80%E7%B4%A2%E6%9D%83%E9%99%90%E4%BD%93%E7%B3%BB%E5%AE%9E%E7%8E%B0%203a2e969f2bd58048ac9cee16cc74e728.md) 

### 文档引用

### [✅如何把引用文档内容返回给用户？](%E2%9C%85%E5%A6%82%E4%BD%95%E6%8A%8A%E5%BC%95%E7%94%A8%E6%96%87%E6%A1%A3%E5%86%85%E5%AE%B9%E8%BF%94%E5%9B%9E%E7%BB%99%E7%94%A8%E6%88%B7%EF%BC%9F%20358e969f2bd58025a43af0bc0b5ab9e3.md)
# ：更多大模型学习资源+V备用fee1024
