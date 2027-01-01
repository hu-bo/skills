---
name: example-hello
description: 向用户展示一个友好的问候，并演示如何运行 Skill 中的脚本。在用户要求查看 Agent Skill 示例、测试本地脚本或创建最小 Skill 时使用。
---

# Example Hello

这是一个最小示例，用于演示 Skill 的目录结构、指令和可选脚本。

## 使用场景

在以下情况使用此 Skill：

- 用户想验证一个 Skill 是否被 Agent 正确发现
- 用户需要一个可以复制的最小 Skill 模板
- 用户要求运行仓库中的问候示例

## 步骤

1. 确认当前目录位于仓库根目录。
2. 从仓库根目录运行脚本：

   ```bash
   ./example-hello/scripts/hello.sh
   ```

3. 也可以直接使用脚本参数：

   ```bash
   ./example-hello/scripts/hello.sh "Agent"
   ```

4. 向用户报告脚本的实际输出，不要只说脚本已运行。

## 边界

- 不修改仓库中的其他文件。
- 脚本只打印文本，不访问网络或用户隐私数据。
