# ✅LLM HelloWorld

---

## title: ✅LLM HelloWorld · 云效 Thoughts · 企业级知识库
url: [https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/69634c3fc71a890001a229d4](https://thoughts.aliyun.com/workspaces/6963289eb0fc2e001bb052eb/docs/69634c3fc71a890001a229d4)
publishedTime: undefined

大模型开发概述✅LLM HelloWorld

已同步

[](https://tcs-devops.aliyuncs.com/thumbnail/1134ecb98bdf9afea315a02b66edaab4fd4b/w/100/h/100)

提醒复制文档链接

收藏

## ✅LLM HelloWorld

## Python环境搭建

**UV**是一个极速的Python包和项目管理工具，使用Rust编写，速度比pip快10-100倍！它不仅能替代pip，还能替代pip-tools、pipx、poetry、pyenv和virtualenv等多个工具。

- 极速安装：比pip快10-100倍
- 统一工具链：一个工具替代pip、pip-tools、pipx、poetry、pyenv、virtualenv等
- 全面的项目管理：支持依赖管理、环境隔离、锁文件
- Python版本管理：安装和管理不同版本的Python
- 工具运行和安装：可以直接运行和安装Python应用
- 脚本支持：运行单文件脚本，支持内联依赖元数据
- 兼容pip：提供pip兼容接口，无需改变现有工作流
- 跨平台支持：支持macOS、Linux和Windows

**安装方式一、独立安装脚本**

macOS/Linux：

```
curl -LsSf <https://astral.sh/uv/install.sh> | shPlain Text
```

Windows：

```
powershell -ExecutionPolicy ByPass -c "irm <https://astral.sh/uv/0.10.5/install.ps1> | iex"Plain Text
```

**安装方式二、使用pip安装**

```
pip install uvPlain Text
```

**安装方式三、Homebrew安装（macOS）**

```
brew install uvPlain Text
```

安装完成后，你可以通过在命令行输入`uv`来验证安装是否成功。

![](https://cdn.nlark.com/yuque/0/2025/png/5378072/1766411289536-07216d5b-7646-4097-87a5-38f45225431e.png)

## UV基本用法

### 创建项目

使用UV创建一个新项目：

```
uv init hello_llmPlain Text
```

![](https://cdn.nlark.com/yuque/0/2025/png/5378072/1766411289470-a218433a-3f5f-458e-abf1-9fa7db9563a1.png)

这个命令会初始化一个新项目，并创建必要的文件结构，包括:

- `.gitignore`：Git忽略文件
- `.python-version`：Python版本信息
- `main.py`：主程序文件
- `pyproject.toml`：项目配置文件
- `README.md`：项目说明文件

### 创建虚拟环境

创建虚拟环境的速度非常快：

```
cd hello_llm uv venvPlain Text
```

这个命令会在项目目录下创建一个`.venv`目录，包含虚拟环境。要激活虚拟环境，使用：

```markdown
# Linux/macOSsource .venv/bin/activate# Windows.venv\\Scripts\\activatePlain Text
```

## 运行

写一段大模型调用的代码：

```python
import os
from openai import OpenAI

try:
    client = OpenAI(
        # 替换成你自己的ak
        api_key="YOUR Access Key",
        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
    )

    completion = client.chat.completions.create(
        model="qwen-plus",
        messages=[
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "你是谁？"},
        ],
    )
    print(completion.choices[0].message.content)
except Exception as e:
    print(f"错误信息：{e}")
```

然后运行命令：

```
uv run hello.pyPlain Text
```

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1767263579698-bef61245-2210-439f-8b8a-15d3d109fca2.png)

提示缺少openai这个模块，那么运行命令添加模块：

```
uv add openaiPlain Text
```

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1767263602963-e9a40b9d-041c-4b42-805f-24a12fb5c0f1.png)

然后重新执行`uv run hello.py`

![](https://cdn.nlark.com/yuque/0/2026/png/5378072/1767263635289-492ebcff-2465-4fa0-b6ce-f068d3476be1.png)
# ：更多大模型学习资源+V备用fee1024
