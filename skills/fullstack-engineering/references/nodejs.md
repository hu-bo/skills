# Node.js Backend

## Service Boundaries

- HTTP handler 只负责 authentication、input validation、调用一个清晰的 domain operation 和 response serialization。
- SQL、provider call 和复杂业务 branching 不进入 route handler。
- 使用一个 canonical schema 驱动 runtime validation、serialization、OpenAPI 和 client type；无法共用时明确生成或同步边界。
- 根据现有项目选择 Fastify、Express、Hono、NestJS 或其他框架，不为风格统一发起 framework migration。

## Async and Concurrency

- 使用 idiomatic Promise/async flow，避免混用 callback、Promise chain 和无 owner 的 background task。
- 将 `AbortSignal`、timeout 和 client disconnect 传播到下游可取消操作。
- 对批量任务使用 `bounded concurrency`，避免无界 `Promise.all` 压垮数据库或 provider。
- background work 需要明确的 lifecycle、retry policy、dead-letter 或失败可见性；请求结束后不能依赖无人管理的 Promise。

## Errors and Security

- 在边界使用 structured error，并集中完成 status/code/message 映射。
- 区分 validation、authentication、authorization、not found、conflict、rate limit 和 unexpected failure。
- 用户拥有的资源查询必须显式包含 ownership 或 tenant scope。
- log 使用 request ID 和结构化字段；敏感 payload、credential、cookie 和 token 必须 redaction。
- retryable write 使用 idempotency 或唯一约束保证结果一致，前提是系统确实存在 retry。

## Maintainability

- configuration、database、authentication、observability 和 feature module 的依赖保持显式。
- 避免仅包装一次调用的 service/repository `pass-through`；只有边界语义或替换价值真实存在时保留。
- 对外部 provider 建立小型 adapter，将 provider-specific shape 限制在边界。
- runtime cleanup 应关闭 server、connection、timer、worker 和 subscription，并允许 graceful shutdown。
