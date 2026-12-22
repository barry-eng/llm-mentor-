# ✅M-Schema的Java实现

---

## title: ✅M-Schema的Java实现 · 云效 Thoughts · 企业级知识库
url: [https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6a577bd4a7c8ff00010b0556](https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6a577bd4a7c8ff00010b0556)
publishedTime:

## ✅M-Schema的Java实现

M-Schema 说白了就是读数据库元数据，按约定格式拼成一段 LLM 好读的文本。官方实现基于 Python 的 SQLAlchemy。

dodo-agentx 是 Java 项目，没必要为了生成一段 schema 描述，还要额外拉一个 Python 脚本进来跑。Java 生态里有现成的对标能力：JDBC 规范里的 `DatabaseMetaData` 接口，JDK 自带，主流关系型数据库驱动都实现了，同样能读表、读列、读主键、读外键。

这节就来讲清楚怎么用 Java 实现 M-Schema。

## 整体架构

把数据库 schema 变成 M-Schema 文本，需要：连接数据库，读元数据，用一个对象把结果装起来，拼成文本，以及避免每次都重复读。

![](https://cdn.nlark.com/yuque/0/2026/png/38485174/1784116426206-34a09d00-cb3b-4c82-94e4-1edc73e2b8cd.png)

|  |  |
| --- | --- |
| 角色 | 职责 |
| **Mschema** | 数据模型（record），装表、字段、外键的结构信息 |
| **MschemaIntrospector** | 连数据库，用 JDBC 读元数据 + 采示例值，组装成 Mschema 对象 |
| **MschemaFormatter** | 把 Mschema 对象格式化成 M-Schema 文本 |
| **MschemaCacheService** | 缓存自省结果，定时刷新 |
| **SchemaProvider** | 策略接口，屏蔽数据源差异，LLM 工具层只调用它 |

最后这个 SchemaProvider 是对外暴露的接口，Agent 的 `listTables` 、 `describeTables` 工具通过它拿数据。工具本身后面单独讲，这篇只聚焦 M-Schema 的实现链路。

## 数据模型

`Mschema` 是一个纯 record，没有业务逻辑，就是装数据的容器，用 Jackson 序列化后存 Redis：

```
public record Mschema(
    String dbId,
    Map<String, TableDef> tables,
    List<FkDef> foreignKeys) {

    public record TableDef(String
```
# ：更多大模型学习资源+V备用fee1024
