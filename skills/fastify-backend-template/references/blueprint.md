# Backend Blueprint

## Project Structure

```text
apps/server/
  package.json
  tsconfig.json
  database/
    drizzle.config.ts
    migrations/                    # Drizzle 生成的 SQL 与 metadata
    client.ts                      # pg pool、Drizzle client factory
    index.ts                       # 稳定 exports
    schema/
      index.ts
      project.table.ts             # table、constraint、index
  src/
    app.ts                         # buildApp(config)：创建与组装，不 listen
    server.ts                      # config、listen、signal、shutdown
    config.ts                      # Zod environment parsing
    scripts/
      openapi-export.ts            # 离线导出实际 route contract
    plugins/
      database.ts                  # app.db、pool ownership、onClose
      errors.ts                    # domain-error -> HTTP mapping
      openapi.ts                   # Swagger 与 Zod transform
    types/
      fastify.d.ts                 # app.db declaration merging
    shared/
      domain-error.ts              # 无 HTTP/ORM 依赖的错误定义
      error.schema.ts              # 公共 error response contract
      pagination.schema.ts        # 有上限的 pagination contract
    modules/
      health/
        health.routes.ts           # liveness / readiness
      projects/
        index.ts                   # feature plugin、local composition
        project.routes.ts          # routes 与 Zod schema 绑定
        project.schema.ts          # request/response；推导 HTTP types
        project.service.ts         # use cases、repository port
        project.repository.ts      # Drizzle persistence adapter
deploy/
  compose.yaml                     # 本地 PostgreSQL、volume、healthcheck
.env.example
.gitignore
package.json
pnpm-workspace.yaml
pnpm-lock.yaml
tsconfig.base.json
eslint.config.mjs
README.md
AGENTS.md
```

用户已有 package scope 时沿用；新项目从项目名推导并统一使用。`database` 是 server 内部目录，不另建 workspace package。server 的 TypeScript 配置使用 `rootDir: "."`、`outDir: "dist"`，包含 `src` 与 `database`，启动入口对应 `node dist/src/server.js`；ESM import extension 和 scripts 必须匹配真实产物，开发 watch 同时覆盖两个目录。

## Application Composition

- `buildApp(config)` 先创建带 Pino redact 的 instance、安装 Zod compiler，再注册 root error handler、OpenAPI、database 和 feature。Swagger 必须先于业务 routes 注册。
- `database` plugin 使用 `fastify-plugin` 共享 `app.db`；feature plugin 保留 encapsulation。所有共享基础设施在使用方之前 ready，声明类型和 runtime decorator 必须对应。
- 在 feature `index.ts` 用 `app.db` 创建 repository，再创建 service，传入 route plugin；普通函数/构造器注入即可。
- `server.ts` 解析 config，处理 startup failure、SIGINT/SIGTERM、`app.close()` 与 shutdown deadline；database owner 在 `onClose` 结束 pool。
- `.env.example` 包含 PORT、HOST、LOG_LEVEL、DATABASE_URL、pool/timeout 配置。明确 `.env` 加载入口，Drizzle CLI 与 API 使用一致配置，真实 secret 不入库。

## Zod Contracts

- 使用 `fastify-type-provider-zod` 的 `validatorCompiler`、`serializerCompiler` 与 `ZodTypeProvider`，在实际声明 route 的 scope 使用 `withTypeProvider<ZodTypeProvider>()`，不假设类型自动跨 plugin 传播。
- request/response 使用 Zod schema，HTTP types 通过 `z.infer` 推导；OpenAPI 采用 provider 支持的 Zod transform，不并行手写 JSON Schema 或 TypeBox。
- request 明确 unknown-key 策略；query 数字有 coercion、范围与默认值；PATCH 拒绝空更新。response 使用明确字段，timestamp 映射为 ISO string，不暴露 ORM row 或内部字段。
- validation failure 为 400；response serialization failure 为 500。schema 不执行 DB lookup；资源存在性与业务检查属于 use case。

## OpenAPI Export

- 提供 server package script `openapi:export`，执行 `src/scripts/openapi-export.ts`；使用已安装的 TypeScript runner，或先 build 再执行 `dist/src/scripts/openapi-export.js`。root script 转发参数，database 随 server 一起构建。
- CLI 接受可选 output path，默认 `apps/server/openapi.json`；相对路径统一以 server package root 解析，绝对路径原样使用。运行时从模块位置确定 package root，兼容 source 与 dist 目录，不依赖调用者 cwd。
- 复用 `buildApp` 和完整 feature registration：在共同 ancestor 注册 `@fastify/swagger` dynamic mode 与 Zod transform，`await app.ready()` 后调用 `app.swagger()`。不要维护第二套 routes 或手写 OpenAPI model。实现依据 [Fastify Swagger](https://github.com/fastify/fastify-swagger)。
- 显式 export mode 仅跳过外部连接探测、后台任务与远程配置加载；保留全部 route、schema、decorator 和权限声明。数据库 client 可惰性创建，repository 构造不得发起 query；导出不需要真实 DB、secret 或监听端口。正常 server startup 仍执行关键依赖检查。
- 为 operation 定义稳定唯一的 `operationId`、tags、request/response 与适用的 security scheme；共享 error schema 必须可解析。Swagger UI 开关不能影响 contract registration。
- 输出 UTF-8、两空格缩进、末尾换行的 JSON；保持确定性，不含时间戳、临时端口或环境 secret。写入前确认文档有效且包含预期业务 paths，使用同目录临时文件再替换目标，失败不破坏既有输出。
- `try/finally` 保证 instance 在成功或失败时都 `close()`；导出失败返回非零退出码，避免强制 `process.exit()` 跳过资源清理。
- 联动前端：`pnpm --filter <server-package> openapi:export ../web/openapi.json`，随后执行前端 Orval generation；只有完整链路成功才交付更新后的 client。README 记录默认路径、参数语义和实际 package 名。

## Database and Transactions

- `apps/server/database` 只负责 schema、client、Drizzle config 与 migrations；feature query 留在 repository。Drizzle persistence schema 与 HTTP contract 分别承担其边界责任，不自动暴露整个 table。
- server 的 `db:generate` 与 `db:migrate` 显式使用 `--config database/drizzle.config.ts`；schema 与 migration 路径统一以 server package root 解析，生成目录为 `database/migrations`。
- repository port 用业务输入/输出表达，Drizzle query builder、row 和 driver error 不泄露到 service。简单投影结构一致时无需机械复制对象。
- service 确定 transaction 范围；需要多个 repository 原子写入时，注入 transaction runner，在 callback 中提供绑定同一个 tx 的 repository，禁止向 service 传入 ORM transaction type。
- 通过数据库 unique/FK/check constraint 保证并发 invariant，repository 按 SQLSTATE 和具体 constraint 映射已知冲突；未知错误保留 cause 并交给统一错误边界。
- project 默认包含 UUID、name、createdAt、updatedAt；update 显式维护 updatedAt。列表使用有上限的 limit、稳定排序与 tie-breaker，所有查询参数化。
- 仅在项目有租户需求时添加 tenant/space context，但启用后所有 repository 操作均强制携带 scope，不能依赖客户端传入角色。
- 使用 `drizzle-kit generate` 生成并提交真实 migration，`drizzle-kit migrate` 独立执行；不在每个 API replica 启动时自动迁移。已发布 migration 不回写，production 不使用 push 替代 migration。

## Domain Errors

- `DomainError` 定义稳定 code、允许公开的 message、可选安全 details 和内部 cause，不包含 HTTP status 或 Fastify 类型。
- HTTP error plugin 集中将 NOT_FOUND、CONFLICT、业务输入错误映射为 404、409、400；未知异常固定返回 500。使用 `{ code, message, requestId, details? }`，不 pass-through 任意异常 message。
- 保留 Fastify 已知 protocol error 的合理状态，例如 malformed JSON、payload too large；框架 404 通过 not-found handler 统一 envelope。
- 为成功和相关失败 status 声明 response schema；日志不包含 token、Cookie、密码、SQL 参数、正文或 secret。

## Runnable Delivery

- root scripts 提供 `dev`、`build`、`start`、`lint`、`typecheck`、`db:generate`、`db:migrate`、`openapi:export`、`compose:up`，正确转发到对应 workspace，命令不得引用缺失文件。
- root `compose:up` 使用 `docker compose -f deploy/compose.yaml up -d`；Compose volume 与环境文件路径按新位置解析。
- liveness 不访问 DB，readiness 执行有 timeout 的轻量 DB 检查，不返回连接串或内部异常。
- README 写明环境要求、配置加载、启动 PostgreSQL、migration、启动 API、OpenAPI 地址及整体 CRUD 调用方式。
- AGENTS.md 记录实际结构、依赖方向、stack contract、错误策略和命令。只创建用户请求的后端工程；已有文件增量合并。
- 启动检查使用完成后的整体调用链，清楚区分已通过的静态校验与实际连接数据库的运行验证。
