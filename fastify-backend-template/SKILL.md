---
name: fastify-backend-template
description: Scaffold a runnable backend template or add a complete business module using Fastify, PostgreSQL, Drizzle ORM, Zod, app.db, and domain-error under apps/server/src/modules. Use when asked to create or initialize this backend scaffold, project structure, or module template; not for general backend maintenance or unrelated frameworks.
---

# Fastify Backend Template

生成可运行、可维护的后端工程，交付真实文件、配置和完整调用链。标题使用 English，说明使用中文，保留准确的 English keyword。本 Skill 独立可用，不依赖其他 Skill。

## Stack Contract

```json
{
  "framework": "fastify",
  "orm": "drizzle",
  "validation": "zod",
  "database": "postgresql",
  "dbDecorator": "app.db",
  "errorStyle": "domain-error",
  "moduleRoot": "apps/server/src/modules"
}
```

默认采用 pnpm workspace、TypeScript strict、ESM、node-postgres。Zod 统一承担 HTTP validation、type inference 与 OpenAPI 转换。采用用户或仓库明确指定的兼容版本；新工程核实依赖的 peer compatibility 并生成 lockfile，不复制过期版本、不使用 prerelease 默认值。

## Workflow

1. 检查目标目录、AGENTS.md、workspace、依赖和相邻模块。已有工程增量接入；发生明确 stack 冲突时说明冲突，不擅自迁移。
2. 读取 [references/blueprint.md](references/blueprint.md)，按其结构生成完整工程或指定 feature。用户只要求 module 时，仅补齐该 module 必需的基础设施。
3. 新工程默认生成一个 `projects` feature，贯通 create、get、paginated list、update、delete、PostgreSQL persistence 和 domain-error；用户给定业务时使用其业务名称。
4. 完成 configuration、dependency wiring、schema、migration、`openapi:export`、启动命令与使用说明。OpenAPI 从实际 route schema 导出，供 Orval 消费。不可用 TODO、空函数、内存数组或假成功替代 persistence。
5. 统一执行 install、lint、typecheck、build 与离线 `openapi:export`；基础设施可用时运行 migration 和启动 smoke check，检查 readiness 及整体 CRUD。只在明确的开发数据库中写入验证数据；外部依赖不可用时如实报告未验证项。
6. 交付实际路径、启动命令、已完成校验与必要的环境配置。

## Maintainability Rules

- 采用 `Business Module + Infrastructure + Composition Root`，业务按 feature 聚合。简单模块避免仅 pass-through 的 controller；复杂模块再在内部细分 application/domain/infrastructure/transport。
- `app.ts` 只 composition；route 绑定 contract 并映射 HTTP；service 拥有 use case；repository 执行 persistence。domain 与 service 不依赖 FastifyRequest/FastifyReply。
- 仅 infrastructure 通过 decorator 共享。repository/service 在 feature plugin 内显式组装，跨模块调用公开 port/event，禁止全局 service locator。
- 文件带 feature prefix；schema、type、OpenAPI 保持 single source of truth。避免 generic repository、BaseService、空 interface 和无实际用途的目录。
- Redis、queue、Worker、auth、SSE/WebSocket、对象存储按实际需求增加，不默认创建占位实现。

## Sources

涉及 API 或兼容性变化时核对 [Fastify Zod provider](https://github.com/turkerdev/fastify-type-provider-zod)、[Drizzle PostgreSQL](https://orm.drizzle.team/docs/get-started/postgresql-existing) 与 [Drizzle migrations](https://orm.drizzle.team/docs/migrations)。
