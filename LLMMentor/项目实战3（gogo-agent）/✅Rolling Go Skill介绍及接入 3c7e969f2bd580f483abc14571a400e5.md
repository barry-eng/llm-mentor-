# ✅Rolling Go Skill介绍及接入

---

## title: ✅Rolling Go Skill介绍及接入 · 云效 Thoughts · 企业级知识库
url: [https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6a6a0dd8c71a8900018a2c96](https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6a6a0dd8c71a8900018a2c96)
publishedTime:

## ✅Rolling Go Skill介绍及接入

**Rolling Go 是一家全球旅行服务数字化分发平台，链接全球旅行资源。 Rolling Go 针对外部接入，提供了MCP和Skill。**

**Rolling Go Skill** 是一套专为 AI 智能体（Agent）和客户端（如 Claude、Cursor 等）打造的全球酒旅服务技能工具包，主要包含 **酒店搜索与预订** 以及 **全球机票查询** 功能。

他们目前提供两个Skill（ [https://www.rollinggo.store/solutions/skills](https://www.rollinggo.store/solutions/skills) ），一个是针对酒店的（ [https://github.com/RollingGo-AI/rollinggo-hotel-skill-cn](https://github.com/RollingGo-AI/rollinggo-hotel-skill-cn) ），能实现查询和预定，一个是针对机票的，只提供查询。

这是我写这个文档的时候最新的skill的内容，和我当时用的时候下载的也不是同一份了，他自己也在更新。

但是内容大差不差，[主要是包括了SKILL.md](http://xn--skill-jq1hpr501a3k1bs2g078h.md/)，安装和使用脚本，以及CLI的参数说明。

[](https://tcs-devops.aliyuncs.com/storage/113xd3fdeb51d62c9555518f34f1ac9609cb?Signature=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJBcHBJRCI6IjVlNzQ4MmQ2MjE1MjJiZDVjN2Y5YjMzNSIsIl9hcHBJZCI6IjVlNzQ4MmQ2MjE1MjJiZDVjN2Y5YjMzNSIsIl9vcmdhbml6YXRpb25JZCI6IiIsImV4cCI6MTc4ODI1Nzg2NywiaWF0IjoxNzg3NjUzMDY3LCJyZXNvdXJjZSI6Ii9zdG9yYWdlLzExM3hkM2ZkZWI1MWQ2MmM5NTU1NTE4ZjM0ZjFhYzk2MDljYiJ9.-orXz4x4rckAEaR62Lx1mU69tXeC6uKjwTJbWayS0U0)

这个skill适合直接在openclaw这样的agent中使用，但是针对我们的这种agent，其实他并不合适，所以后面我们需要对他做比较大的改造和支持。

### rgh的鉴权方式

#### ✅基于OAuth PKCE + 本地回调做鉴权

我们还集成了rolling go的工具，他会用到一个CLI命令rgh，源码在这:[https://www.npmjs.com/package/@rollinggo/hotel](https://www.npmjs.com/package/@rollinggo/hotel) rgh实现了一个非常标准的 OAuth 2.0 + PKCE 登

LLMentor

### rgh的适配改造

#### ✅改造外部Skill使其具备生产环境可用性

我们需要针对rgh这个CLI做改造，需要靠改造解决以下问题： 1、用户 A 登录后，用户 B 以 A 的身份下单了 2、用户在一个节点登录成功，下一句话就说他没登录 3、用户明明登出了，换个节点又是已登录 4、用了一段时间，突然要求重新授权

LLMentor

![](https://g.alicdn.com/aone-tb/thoughts-front/images/no-search-result.c0ec38f7.png)

你可以将零散的思绪与文字先整理为草稿
# ：更多大模型学习资源+V备用fee1024
