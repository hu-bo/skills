# Fastify Modular Monolith

Fastify 仅作为 HTTP/transport layer 与 composition runtime。业务代码按 domain 组织，优先采用可演进的 Modular Monolith；不要把项目写成横向分层的 demo，也不要在第一天引入完整 DDD 或微服务。

## Architecture Boundaries

- 固定依赖方向：`route -> controller -> service -> repository/port`；`domain/application` 不得依赖 `FastifyRequest`、`FastifyReply` 或 plugin instance。
- `route` 只声明 protocol、schema、hook 和 controller；`controller` 只完成输入输出映射；`service` 承载 use case、业务 decision 与 transaction；`repository` 只实现 persistence port。
- 不允许在 route/controller 中写 SQL、transaction、provider 分支或跨模块编排。
- 模块只通过公开 port、event 或 `index.ts` API 协作，不导入其他模块内部文件。
- 独立的 `core/compiler/runtime/worker/storage` 不依赖 Fastify；推荐依赖方向为 `server -> runtime -> compiler -> core`。

## Recommended Structure

```text
apps/
├─ server/
│  ├─ database/                      # Drizzle schema/client/migrations/config
│  └─ src/
│     ├─ app.ts                         # buildApp：composition，不 listen
│     ├─ server.ts                      # config、listen、signal、shutdown
│     ├─ modules/
│     │  └─ <feature>/
│     │     ├─ <feature>.routes.ts      # route plugin 与 schema 绑定
│     │     ├─ <feature>.controller.ts  # HTTP input/output mapping
│     │     ├─ <feature>.service.ts     # use case 与 transaction owner
│     │     ├─ <feature>.repository.ts  # persistence adapter；需要时才创建
│     │     ├─ <feature>.schema.ts      # request/response contract
│     │     ├─ <feature>.types.ts       # feature-only type；需要时才创建
│     │     └─ index.ts                 # module public API
│     ├─ plugins/
│     │  ├─ database.ts
│     │  ├─ redis.ts
│     │  ├─ auth.ts
│     │  ├─ logger.ts
│     │  ├─ runtime.ts
│     │  └─ storage.ts
│     ├─ transport/
│     │  ├─ sse.ts
│     │  └─ websocket.ts
│     └─ shared/
│        ├─ errors.ts
│        ├─ auth.ts
│        ├─ pagination.ts
│        └─ validation.ts
└─ worker/
   └─ src/
      ├─ main.ts
      └─ worker-host.ts
packages/
├─ core/
├─ compiler/
├─ runtime/
└─ adapters/
```

- 按业务 `feature` 聚合代码，禁止创建全局 `controllers/`、`services/`、`repositories/` 目录。
- 文件使用 feature prefix，避免大量含义不明的 `routes.ts`、`service.ts`。
- 没有独立责任就不建文件：简单 feature 可以只有 `routes + service + schema`。
- `shared` 只容纳真正跨模块且语义稳定的能力；禁止形成无 owner 的 `helpers`、`utils` 或 `common` 垃圾场。

## Composition Root

- `app.ts` 只创建 instance、按依赖顺序注册 infrastructure 与 feature plugin；不得承载业务逻辑或堆积大量 `app.get/post(...)`。
- `server.ts` 负责读取 typed config、调用 `listen()`、处理 signal 与 bounded graceful shutdown；保持 `buildApp()` 无 process-level side effect。
- 每个 feature 是独立 Fastify plugin，在模块内部创建 repository、service、controller 并注册 routes，使依赖关系局部、显式、可替换。
- 默认保留 `register()` 的 encapsulation。使用 `/api`、`/internal`、`/webhooks`、`/admin` 等 plugin tree 隔离 auth、rate limit、hook 与 error semantics。
- `fastify-plugin` 仅用于确实需要跨 sibling context 共享的 infrastructure plugin。
- Fastify decorator 只暴露 `db`、`redis`、`queue`、`runtime`、`storage` 等长生命周期 infrastructure singleton；不要把所有 service 注册成全局 DI container。
- decorator 的 runtime registration、TypeScript declaration merging 与 registration order 必须一致；request-scoped mutable value 必须逐请求初始化。

## Module Evolution

初期统一使用 `routes/controller/service/repository/schema`，让调用链一眼可见。模块复杂度真实增长后，再在该 feature 内部演进：

```text
<feature>/
├─ application/       # use cases、ports
├─ domain/            # entities、policies、domain errors
├─ infrastructure/    # repository、provider adapters
├─ transport/         # Fastify routes、controllers、schemas
└─ index.ts
```

只有出现多个 use case、复杂 invariant、多种 adapter 或明确复用需求时才升级结构。演进保持 module public API 不变，避免目录重构向调用方扩散。

## Contracts and Data Flow

- 选择一种 canonical schema source，统一生成或推导 runtime validation、TypeScript type、OpenAPI 与 client；禁止并行手写多套 contract。
- 为 `body`、`params`、`querystring`、必要 headers 和各 response status 声明完整 schema。response schema 同时承担 serialization boundary，防止泄露 internal field。
- 初始 validation 保持同步、纯计算且有大小边界；database lookup、tenant membership 与 resource ownership 放在 authorization/use case。
- transaction 由单个 service/use case 拥有，repository 接收 transaction context，不得自行开启隐式 transaction。
- tenant-owned query 必须显式携带 `tenantId` 与必要 ownership predicate；写操作根据风险设计 idempotency、revision/hash stale check、audit 与 transactional outbox。
- 长耗时、可重试任务由 API 发布到 queue，独立 Worker 消费并调用 runtime；不要让 Worker 生命周期依附 HTTP process。
- streaming use case 返回 `AsyncIterable<Event>` 或等价 domain stream；SSE/WebSocket adapter 负责协议序列化、backpressure、disconnect 与 heartbeat，service 不调用 `reply.raw.write()`。

## Database and ORM

- 默认推荐 `PostgreSQL + Drizzle ORM`。PostgreSQL 负责 constraint、index、transaction 与 concurrency invariant；不要只在 application code 中模拟数据库约束。
- Drizzle `schema/client/migrations/config` 放在 `apps/server/database/`，作为 server 内部目录随 server 构建，不另建 database workspace package；feature repository 仍保留在所属模块，避免形成全局 query service。
- Drizzle schema 是 persistence model，不是 domain model 或 HTTP contract。row、query builder 和 ORM error 不得越过 repository boundary。
- `database` plugin 创建并 decorate connection pool，由 `onClose` 释放；service/use case 拥有 transaction，repository 同时接受 `db` 或 transaction context。
- query 使用显式 projection、明确 join 与 tenant predicate，避免无界列表、隐式 N+1 和不必要的 `select *`。复杂查询可以使用 parameterized SQL，但必须封装在 repository。
- migration 文件纳入版本控制并按顺序执行；已进入共享环境的 migration 不回写，使用新的 forward migration 修正。production 不使用 schema push 代替 migration。

## HTTP and Operations

- `onRequest` 只做 request context、credential extraction 等不依赖 body 的工作；依赖 validated input 的 authorization 放在 `preHandler`，资源 invariant 仍由 use case 保证。
- root `setErrorHandler` 将 application error 映射为稳定、安全的 error envelope；unexpected error 只记录服务端 detail，不向客户端透传任意 `error.message`。
- 使用结构化 Pino log 与 request ID；集中 redact token、Cookie、secret、正文、Prompt、个人数据和大 payload。
- config 在 startup 一次性校验；关键依赖 ready 后再接流量。资源由 owner plugin 在 `onClose` 释放，shutdown 通过 `fastify.close()` 停止接收新请求并设置 deadline。
- 明确配置 `bodyLimit`、timeout、CORS allowlist、security headers 与 route-scoped rate limit。仅在可信 proxy 拓扑明确时启用受限 `trustProxy`。
- API process 保持 stateless；多实例共享的 session、rate limit、job state 与 coordination 放入外部 infrastructure。

## Maintainability Checklist

- `app.ts` 是否只做 composition，业务是否都位于 feature module？
- 业务代码是否完全不知道 Fastify，依赖方向是否单向？
- module 是否本地组装依赖，并只公开稳定 API/port/event？
- decorator 是否仅承载共享 infrastructure，而非隐式 service locator？
- contract 是否只有一个 canonical source，response boundary 是否明确？
- transaction、tenant scope、idempotency、outbox 与 queue 是否各有唯一 owner？
- Drizzle model 是否止于 repository，migration 与数据库 constraint 是否完整？
- Worker 与 streaming transport 是否和 HTTP/use case 正确解耦？
