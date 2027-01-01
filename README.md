# Skills

共享的 Agent Skills 仓库，可供 Claude、Codex、OpenCode 使用，也能作为
[CC Switch](https://github.com/farion1231/cc-switch) 的技能仓库被识别。
目录布局参考官方 [anthropics/skills](https://github.com/anthropics/skills)。

Skill 是一个包含说明和可选资源的目录。Agent 发现 Skill 后，会根据 `SKILL.md`
中的描述决定何时加载并执行其中的指令。

## 仓库结构

```text
skills-repo/
├── README.md
├── template/               # 最小 Skill 模板（复制后改名使用）
│   └── SKILL.md
├── skills/                 # 所有技能，每个子目录一个 Skill
│   ├── example-hello/
│   │   ├── SKILL.md
│   │   ├── cases.json
│   │   └── scripts/
│   │       └── hello.sh
│   └── <skill-name>/
│       ├── SKILL.md        # 必需：元数据和 Agent 指令
│       ├── cases.json      # 必需：评测用例（见「Skill 评测」）
│       ├── scripts/        # 可选：可执行脚本
│       ├── references/     # 可选：参考文档
│       └── assets/         # 可选：模板、图片或其他资源
├── scripts/
│   ├── evaluate.py
│   └── test_evaluate.py
└── evaluations/
    └── latest.json
```

`skills/` 下的目录名和 `SKILL.md` 中的 `name` 应保持一致，并使用小写字母、
数字和连字符。

## 示例：example-hello

[`skills/example-hello/SKILL.md`](skills/example-hello/SKILL.md) 展示了一个完整
的最小 Skill：

- 使用 YAML front matter 声明 `name` 和 `description`
- 说明何时使用该 Skill
- 提供可执行步骤
- 在需要时调用 `scripts/hello.sh`

只要一个带 front matter 的 `SKILL.md` 也可以：复制 `template/` 目录起步。

## 安装 Skill

### 从仓库本地安装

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
cp -R skills/example-hello ~/.codex/skills/example-hello
```

项目级安装只需把目录复制到对应 Agent 的项目目录：

```bash
mkdir -p .codex/skills
cp -R skills/example-hello .codex/skills/example-hello
```

安装后重启或重新加载 Agent 会话。如果 Agent 已运行，可在新的会话中再次确认
已加载该 Skill。

### 使用符号链接开发

仓库中的 Skill 可以通过符号链接直接暴露给 Agent，修改后无需重复复制：

```bash
mkdir -p ~/.codex/skills
ln -s "$(pwd)/skills/example-hello" ~/.codex/skills/example-hello
```

不要只链接仓库根目录；Skill 目录中必须直接包含 `SKILL.md`。

### 作为 CC Switch 技能仓库

本仓库的 `skills/<skill-name>/SKILL.md` 布局与 `anthropics/skills` 一致，
CC Switch（v3.8+）在「Skills → 仓库管理」中添加自定义仓库时会递归扫描
`SKILL.md`，可自动发现全部技能：

1. 仓库 URL 填 `hu-bo/skills`，分支填 `main`（或指定含技能的分支）。
2. 到「仓库」页签刷新后即可看到技能列表，点「安装到」选择应用。
3. 主副本存放在 CC Switch 的存储目录（默认 `~/.cc-switch/skills/`），
   按应用开关同步软链接或副本。

注意：CC Switch 的**本地导入**只识别平铺的 `<skill-name>/SKILL.md` 一层
目录，不要把整个仓库目录拷进 `~/.cc-switch/skills/` 期望被识别；统一走
「仓库」渠道安装更新。

## 添加新 Skill

1. 创建目录（可从 `template/` 复制起步）：

   ```bash
   mkdir -p skills/<skill-name>/{scripts,references,assets}
   ```

2. 创建 `skills/<skill-name>/SKILL.md`：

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
   test -f skills/<skill-name>/SKILL.md
   sed -n '1,160p' skills/<skill-name>/SKILL.md
   ```

5. 提交并推送：

   ```bash
   git switch -c add-<skill-name>
   git add skills/<skill-name>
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

## Skill 评测

评测分为两步：**静态检查是运行模型前的门槛**，通过后才使用 OpenCode 对 good
和 bad case 做触发评测。评测工具只依赖 Python 标准库；运行模型需要本机安装并
配置 [OpenCode CLI](https://opencode.ai/docs/cli/)。

### 配置 OpenCode 和模型供应商

在仓库根目录创建 `.env`（已加入 `.gitignore`，不要提交密钥）：

```dotenv
# OpenCode 格式为 provider/model；换成你已配置的供应商和模型
OPENCODE_MODEL=anthropic/claude-sonnet-4-5
ANTHROPIC_API_KEY=your-api-key
```

OpenCode 需要已安装并能通过 `opencode` 命令运行。供应商密钥按 OpenCode 的供应商
配置要求放入 `.env`；自定义供应商或 base URL 还需按 OpenCode 文档在其配置文件中
声明。也可在 shell 环境中设置变量，shell 中已有的值优先于 `.env`。

### 为 Skill 编写 good/bad case

在 Skill 目录的 `skills/<skill-name>/cases.json` 中维护用例：

```json
{
  "good": [
    {
      "id": "hello-agent",
      "prompt": "用问候示例向 Agent 打个招呼。",
      "assert_contains": ["Hello, Agent!"]
    }
  ],
  "bad": [
    {
      "id": "unrelated-math",
      "prompt": "计算 17 乘以 23。",
      "assert_contains": ["391"]
    }
  ]
}
```

good case 预期调用此 Skill，bad case 预期不调用；`assert_contains` 可选，用于
检查最终回复中必须出现的文本（不区分大小写）。每个 case 都会在隔离的临时项目
中运行，只将当前待测 Skill 暴露给 OpenCode。

### 执行

```bash
# 基准：只检查所有 Skill 的 front matter、目录名和 good/bad case 结构
python3 scripts/evaluate.py check

# 先静态检查，通过后使用 OpenCode 运行全部用例
python3 scripts/evaluate.py run

# 只运行一个 Skill，或临时指定模型
python3 scripts/evaluate.py run --skill example-hello
python3 scripts/evaluate.py run --model openai/gpt-4.1
```

退出码非零表示静态检查失败、运行器配置错误或有 case 未通过。评测报告默认写入
`evaluations/latest.json`，包含模型、每条用例的预期/实际触发、结果和回复；报告
不包含 `.env`。评测报告是有意保留的仓库文件，可以和 Skill 一起审阅并提交：

```bash
git add skills/example-hello/cases.json evaluations/latest.json
git commit -m "Add skill evaluation results"
```

检查评测脚本自身（不调用 OpenCode 或外部模型）：

```bash
python3 -m unittest discover -s scripts -p 'test_*.py'
```
