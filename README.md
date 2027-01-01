# Skills

共享的 Agent Skills 仓库，可供 Claude、Codex 和 OpenCode 使用。

Skill 是一个包含说明和可选资源的目录。Agent 发现 Skill 后，会根据 `SKILL.md`
中的描述决定何时加载并执行其中的指令。

## 仓库结构

```text
skills/
├── README.md
└── example-hello/
    ├── SKILL.md
    └── scripts/
        └── hello.sh
```

每个 Skill 都使用以下结构：

```text
<skill-name>/
├── SKILL.md          # 必需：元数据和 Agent 指令
├── scripts/          # 可选：可执行脚本
├── references/       # 可选：参考文档
└── assets/           # 可选：模板、图片或其他资源
```

目录名和 `SKILL.md` 中的 `name` 应保持一致，并使用小写字母、数字和连字符。

## 示例：example-hello

仓库中的 [`example-hello/SKILL.md`](example-hello/SKILL.md) 展示了一个完整的最小
Skill：

- 使用 YAML front matter 声明 `name` 和 `description`
- 说明何时使用该 Skill
- 提供可执行步骤
- 在需要时调用 `scripts/hello.sh`

可以直接让 Agent 读取 `example-hello/SKILL.md`，或先把该目录安装到你的 Agent
Skill 路径中。

## 安装 Skill

### 从仓库本地安装

在仓库根目录执行：

```bash
git clone https://github.com/hu-bo/skills.git
cd skills
```

将需要的 Skill 目录复制到相应 Agent 的 Skill 目录。以下是常见目录：

| Agent | 用户级目录 | 项目级目录 |
| --- | --- | --- |
| Claude | `~/.claude/skills/<skill-name>/` | `.claude/skills/<skill-name>/` |
| Codex | `~/.codex/skills/<skill-name>/` | `.codex/skills/<skill-name>/` |
| OpenCode | `~/.config/opencode/skills/<skill-name>/` | `.opencode/skills/<skill-name>/` |

例如，安装 `example-hello`：

```bash
mkdir -p ~/.codex/skills
cp -R example-hello ~/.codex/skills/example-hello
```

项目级安装只需把目录复制到对应 Agent 的项目目录：

```bash
mkdir -p .codex/skills
cp -R example-hello .codex/skills/example-hello
```

安装后重启或重新加载 Agent 会话。如果 Agent 已运行，可在新的会话中再次确认
已加载该 Skill。

### 使用符号链接开发

仓库中的 Skill 可以通过符号链接直接暴露给 Agent，修改后无需重复复制：

```bash
mkdir -p ~/.codex/skills
ln -s "$(pwd)/example-hello" ~/.codex/skills/example-hello
```

不要只链接仓库根目录；Skill 目录中必须直接包含 `SKILL.md`。

## 添加新 Skill

1. 在仓库根目录创建目录：

   ```bash
   mkdir -p <skill-name>/{scripts,references,assets}
   ```

2. 创建 `SKILL.md`：

   ```markdown
   ---
   name: skill-name
   description: 用一句话说明这个 Skill 做什么，以及适合在什么场景调用。
   ---

   # Skill 名称

   ## 使用场景

   说明触发此 Skill 的具体任务。

   ## 步骤

   1. 明确第一步要做什么。
   2. 如需使用脚本或资源，说明相对路径。
   3. 描述成功时的输出格式或验收标准。

   ## 注意事项

   列出必须遵守的限制、边界和异常处理。
   ```

3. 只在确实需要时添加脚本或资源，并保持相对路径清晰。

4. 在仓库中测试：

   ```bash
   test -f <skill-name>/SKILL.md
   sed -n '1,160p' <skill-name>/SKILL.md
   ```

5. 提交并推送：

   ```bash
   git switch -c add-<skill-name>
   git add README.md <skill-name>
   git diff --cached
   git commit -m "Add <skill-name> skill"
   git push -u origin add-<skill-name>
   ```

## 编写建议

- `description` 要包含**做什么**和**何时使用**，不要写成模糊的营销语句。
- 默认只放必要指令，复杂细节放到 `references/` 并在正文中引用。
- 把脚本做成可重复执行的命令，不要在 `SKILL.md` 中隐藏环境相关假设。
- 使用相对路径引用脚本和资源。
- 一个 Skill 只处理一个清晰的工作流。
- 除非已有约定，脚本应避免依赖未声明的工具和网络服务。
