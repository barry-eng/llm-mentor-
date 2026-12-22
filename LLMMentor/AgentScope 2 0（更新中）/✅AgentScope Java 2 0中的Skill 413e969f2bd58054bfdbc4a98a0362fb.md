# ✅AgentScope Java 2.0中的Skill

---

## title: ✅AgentScope Java 2.0中的Skill · 云效 Thoughts · 企业级知识库
url: [https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6a855638a7c8ff00013502ea](https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/6a855638a7c8ff00013502ea)
publishedTime:

## ✅AgentScope Java 2.0中的Skill

在1.0中，我们想要给一个Agent注册Skill，需要用SkillBox，用如下方式加载skill和注册到agent上：

```
AgentSkillRepository skillRepository = new ClasspathSkillRepository("");
SkillBox skillBox = new SkillBox(toolkit);
skillBox.registerSkill(skillRepository.getSkill("tuniu-cli"));
ReActAgent agent = ReActAgent.builder()..skillBox(skillBox).build();
Plain Text
```

2.0 里 SkillBox 类和 Builder.skillBox(...) 方法被标记为 @Deprecated(forRemoval = true, since = "2.0.0")，下个 minor 版本会被干掉。替代方案是 AgentSkillRepository 接口加 DynamicSkillMiddleware。

AgentSkillRepository原来就有的，并不是2.0新增的，只不过在2.0中可以不用SkillBox在桥接一把了，AgentSkillRepository就能直接注册给Agent了：

```
AgentSkillRepository
 skillRepo = new ClasspathSkillRepository("");
ReActAgent agent = ReActAgent.builder().skillRepository(skillRepo).build();
Plain Text
```

**AgentSkillRepository 接口** 。继承 AutoCloseable。提供了getSkill / getAllSkillNames / getAllSkills等读方法，save(List, boolean force) / delete等写方法，外加 isWriteable 标明来源是否可写。要接自己的技能存储（比如 Nacos、对象存储），实现这个接口即可。

skillRepository(...) 可以调用多次。

**Builder 装配** 。skillRepository(...) 替换 skillBox(...)，官方示例里的注释原话就是 // replaces.skillBox(skillBox)。这个方法可以调多次，多个仓库按注册顺序合成。

**DynamicSkillMiddleware** 。这个middleware会在注册至少一个仓库后 build 时自动装上。它挂在 onSystemPrompt，每次 call 前重新遍历所有仓库合成技能清单、重新生成提示词；对合成结果算 SHA-256 签名，和上次一致就直接复用，仓库没变不重复扫盘。

```
if (!skillRepositories.isEmpty() && dynamicSkillsEnabled) {
    middlewares.add(
            new DynamicSkillMiddleware(
                    List.copyOf(skillRepositories),
                    agentToolkit,
                    skillFilter != null ? skillFilter : SkillFilter.all(),
                    skillCodeExecutionEnabled,
                    skillWorkDir));
}
Plain Text
```

### Demo

```
public class SkillDemo {

    public static void main(String[] args) throws IOException {
        String apiKey = "sk-fa5d4336bd26444cad9982ab43543bf3";

        // 第二个参数 writeable=false，只读打开本地技能目录
        ClasspathSkillRepository skillRepo = new ClasspathSkillRepository("skill");

        ReActAgent agent = ReActAgent.builder()
                .name("Reporter")
                .sysPrompt("You are a assistant. Use available skills.")
                .model(DashScopeChatModel.builder()
                        .apiKey(apiKey)
                        .modelName("qwen-max")
                        .build())
                .toolkit(new Toolkit())
                .skillRepository(skillRepo)   // 1.0 这里写 .skillBox(skillBox)
                .build();

        Msg reply = agent.call(new UserMessage("你都有哪些技能？")).block();
        System.out.println(reply.getTextContent());
    }
}

输出结果：

我目前可用的技能包括：

- **域名创意生成器**：这个技能可以为你的项目生成有创意的域名，并检查这些域名在多个顶级域名（如.com, .io, .dev, .ai等）下的可用性。它可以节省你大量的头脑风暴时间和手动检查时间。

如果你需要使用上述技能或想了解更详细的使用说明，请告诉我！
Plain Text
```

![](https://g.alicdn.com/aone-tb/thoughts-front/images/no-search-result.c0ec38f7.png)

你可以将零散的思绪与文字先整理为草稿

添加子内容
# ：更多大模型学习资源+V备用fee1024
