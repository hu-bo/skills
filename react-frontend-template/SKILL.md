---
name: react-frontend-template
description: Scaffold a runnable frontend template or complete feature using React, Vite, TypeScript, TanStack Router, TanStack Query, shadcn/ui with Base UI, Tailwind CSS, Zustand, React Hook Form, Zod, and Orval. Use for initializing this frontend stack, project structure, or feature template; not for unrelated frameworks or general frontend maintenance.
---

# React Frontend Template

创建结构清晰、视觉一致、可运行的前端工程。标题使用 English，说明使用中文，保留 English keyword。本 Skill 独立可用；以成熟 library 减少重复代码，用明确的 state ownership 保持可维护性。

## Stack Contract

```json
{
  "framework": "react",
  "buildTool": "vite",
  "language": "typescript",
  "router": "tanstack-router",
  "serverState": "tanstack-query",
  "ui": "shadcn/ui",
  "primitives": "base-ui",
  "styling": "tailwindcss",
  "clientState": "zustand",
  "forms": "react-hook-form",
  "validation": "zod",
  "apiGeneration": "orval",
  "featureRoot": "apps/web/src/features"
}
```

默认 pnpm workspace、TypeScript strict、ESM 和 Vite SPA。采用 shadcn/ui 的 Base UI 组件体系；TanStack Router 负责路由。依赖安装前核对 compatible stable versions、peer dependencies 与生成器参数，使用 lockfile 固定结果。

## Workflow

1. 检查 AGENTS.md、workspace、现有 UI、API contract、依赖与品牌约定。增量接入已有工程，明确 stack 冲突；用户仅要求 feature 时限定改动范围。
2. 读取 [references/blueprint.md](references/blueprint.md)，生成配置、application shell、routing、数据访问与 feature 的真实文件。
3. 新工程默认创建 `projects` 列表、详情与创建/编辑表单，展示完整 navigation、query、mutation 和错误恢复；用户指定业务时使用其业务。
4. 优先使用后端真实 OpenAPI。没有 contract 时，生成清楚标注的 provisional OpenAPI fixture 与隔离的 development mock，保证页面可运行，并报告待接入项；不得宣称 mock 为真实集成。
5. 完成主要功能后统一运行 API generation、lint、typecheck、build，并在可用浏览器中检查核心操作、窄屏、键盘与异步状态；报告未验证项。
6. 交付实际路径、启动命令、API 来源和关键设计选择。

## Library Responsibilities

| Concern | Owner | Boundary |
|---|---|---|
| Navigation、URL search | TanStack Router | route tree、params、validated search、loader |
| Remote data | TanStack Query | query cache、mutation、invalidation |
| API client | Orval | 从 OpenAPI 生成 model、request、query options/hooks |
| Accessible interaction | Base UI | keyboard、focus、overlay、component behavior |
| Owned UI source | shadcn/ui | 基于 Base UI 的项目组件源码 |
| Visual system | Tailwind CSS | semantic tokens、responsive layout、states |
| Form draft | React Hook Form + Zod | dirty/touched、parsing、field error |
| Shared client state | Zustand | 跨组件 UI preference/workflow；不复制 remote data |
| Local interaction | React state | 就近管理临时 UI state |

Zustand 只在确有跨组件状态时建 store。按需使用 `clsx + tailwind-merge` 的唯一 `cn()`、`class-variance-authority` 和 `lucide-react`，不添加职责重复的 library。

## Maintainability Rules

- 按 feature 组织业务，routes 只做 composition。`components/ui` 不依赖 API 或业务 wording；不为每个组件建立 pass-through wrapper。
- 每份状态只设一个 owner，其他位置使用 selector 或 derived value；禁止 effect 双向同步 URL、form、Query 与 store。
- generated client 与 route tree 不手改。HTTP contract 来自 OpenAPI，表单 schema 只表达输入转换和 UX 约束，不复制一套 API model。
- 重复设计值进入 semantic token，复杂交互复用成熟 primitive。页面必须有清晰 hierarchy、主要动作、响应式布局和真实状态反馈。

## Sources

涉及集成与版本变化时读取 [shadcn/ui](https://ui.shadcn.com/docs/cli)、[TanStack Router Vite](https://tanstack.com/router/latest/docs/installation/with-vite)、[Query prefetching](https://tanstack.com/query/latest/docs/framework/react/guides/prefetching)、[Orval custom client](https://orval.dev/docs/guides/custom-client/)。
