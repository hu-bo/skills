---
name: fullstack-engineering
description: Design, implement, refactor, review, and maintain full-stack software across frontend, Node.js backend, Fastify, Python, and Go, including Casdoor/Auth Service authentication and MinIO private object storage. Use for web UI, API, service, cross-stack feature, enterprise Fastify application, authentication, authorization, file upload/storage, architecture, code quality, testing, or maintainability work. Apply other framework-specific guidance only when the repository or user selects that framework; do not use for non-development writing or analysis.
---

# Full-stack Engineering

以简洁、可维护、对人类友好的方式完成软件工程任务。优先减少概念数量、隐藏状态和重复事实源；复杂度确实存在时，用清晰边界和可命名的抽象承载它。

## Workflow

1. 先检查仓库结构、现有约定、依赖、测试和相邻实现，再决定改动位置。
2. 明确用户可观察的结果、数据流、状态变化和失败语义。不要把框架结构误当成业务设计。
3. 优先复用现有边界和 `single source of truth`。避免创建重复配置、平行类型或只做参数转发的 `pass-through` 层。
4. 选择最直接且完整的实现。只有重复已经出现、变化轴明确、抽象后更容易命名和测试时才抽象。
5. 按任务涉及的技术域读取对应 reference；不要加载无关语言规则。
6. 完成实现后执行与风险相称的 format、lint、typecheck、test 和 build，并报告未验证部分。

## Routing

- 涉及模块边界、跨层设计、重构或复杂逻辑时，读取 [references/architecture.md](references/architecture.md)。
- 涉及页面、组件、样式、交互或浏览器状态时，读取 [references/frontend.md](references/frontend.md)。
- 涉及 Node.js、TypeScript 服务端、API 或 Worker 时，读取 [references/nodejs.md](references/nodejs.md)。
- 仓库使用 Fastify，或任务明确涉及 Fastify route、plugin、hook、schema、decorator、server 时，同时读取 [references/frameworks/fastify.md](references/frameworks/fastify.md)。
- 涉及 Casdoor、`@hquant/casdoor`、`@nova/casdoor`、`auth.8and1.cn`、OAuth/OIDC 登录、access token、Auth Service 或登录鉴权时，读取 [references/capabilities/casdoor-auth.md](references/capabilities/casdoor-auth.md)。
- 涉及 MinIO、S3-compatible private storage、文件上传、presigned URL、bucket 或 object lifecycle 时，读取 [references/capabilities/minio-storage.md](references/capabilities/minio-storage.md)。
- 涉及 Python 应用、服务、脚本或数据处理时，读取 [references/python.md](references/python.md)。
- 涉及 Go 应用、服务、CLI 或并发处理时，读取 [references/golang.md](references/golang.md)。
- 全栈任务读取所有实际涉及的技术域，并沿一次用户操作检查 `UI -> transport -> domain -> persistence/provider -> response/event -> UI`。
- 若以后存在其他 `references/frameworks/<name>.md` 或 `references/devops/<name>.md`，仅在仓库采用该技术或用户明确指定时读取。

## Core Rules

- 优先级依次为：用户明确要求、仓库现有约定、已选框架规则、语言规则、本 Skill 的默认建议。
- 保持依赖方向清晰，业务规则不依赖 HTTP、UI、ORM 或具体 provider 的偶然结构。
- 每类状态只设一个 owner；缓存、表单草稿、URL、stream、持久化数据不要混为一个状态容器。
- 错误必须在合适边界被分类和转换，禁止泄露 token、secret、stack trace、SQL、prompt 或原始 provider body。
- 并发必须有 owner，使用 timeout、cancellation、`bounded concurrency` 和必要的 idempotency。
- 注释解释原因、约束和不变量，不复述代码。命名优先表达业务含义，不用模糊缩写。
- 不为假想复用建立 `generic framework`、万能 helper、空 interface 或过深目录。
- 不因个人偏好迁移框架、状态库、ORM、测试工具或视觉系统。
- 不要为每个简单功能、局部修改或开发步骤单独创建测试文件，也不要在开发过程中反复追加零散测试。
- 完成全部主要功能后，再统一编写并运行一套覆盖本次整体功能、关键流程和必要异常场景的综合测试。

## 跨语言的条件与复杂度规则

- 三目运算符及各语言等价的行内条件表达式只用于简单二选一。同一表达式中禁止嵌套或串联三目。给已有二选一增加第三种结果时，在本次改动中重写这处判断。
- 按条件之间的关系选择写法。同一状态对应若干固定值时可用映射表，有分支逻辑时可用 `switch`、`match` 或语言惯用的多路分支。多个条件可能同时成立时，用有序分支写明优先级。遇到可以独立结束的前置条件，可提前返回，让主流程顺序展开。
- 增加规则前，先找到已有决策点。多处消费同一判断结果时，让它们复用该结果。只有一段逻辑能用业务概念独立命名、且提取后调用处更易读时，才为它单独拆函数。避免用长布尔链、零散标志位或逐层转发的 helper 隐藏复杂度。
- 提交前复查本次改动的决策点，移除被新逻辑取代的旧判断和无用中间状态。改写分支时核对条件重叠时谁优先、未命中时走哪条路径，以及短路求值和副作用的执行时机。

## Extension Contract

新增 framework 或 DevOps 能力时，创建聚焦的 reference，并在 `Routing` 中增加精确触发条件：

```text
references/frameworks/react.md
references/frameworks/fastapi.md
references/capabilities/casdoor-auth.md
references/capabilities/minio-storage.md
references/devops/drone.md
references/devops/docker.md
```

扩展文件只记录会改变实现决策的特有规则，不复制语言通则或官方手册。若规则只适用于单个仓库，应放入仓库约定而不是此通用 Skill。

## Delivery

交付时简要说明结果、关键设计选择、验证证据和剩余风险。不要用大段过程记录淹没用户真正需要的信息。
