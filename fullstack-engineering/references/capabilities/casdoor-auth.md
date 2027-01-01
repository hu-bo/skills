# Casdoor and Auth Service

本能力适用于使用 Casdoor 作为 identity provider，并通过自有 Auth Service（默认 `https://auth.8and1.cn`）和封装 SDK 接入的系统。业务应用不直接持有 Casdoor `clientSecret`、certificate 或管理端配置。

## System Boundary

```text
Browser
  -> wrapped Casdoor client SDK
  -> Auth Service /api/apps/{appName}/oauth/*
  -> Casdoor OAuth/OIDC

Browser -> Bearer access token -> Business API
Business API -> token verification / current user -> Auth Service /api/me
Business API -> tenant/space/resource authorization -> local authz domain
```

- Browser 只配置 `appName`、`authApiBase`、`redirectUri`、`logoutRedirectUri` 和明确的 token storage policy。
- Casdoor endpoint、client ID、client secret、certificate、organization mapping 和 provider configuration 只存在 Auth Service。
- 业务服务依赖小型 `AuthServiceClient`/`IdentityVerifier` port，不直接依赖 `casdoor-nodejs-sdk`。
- Authentication 回答“用户是谁”；tenant、space、document 等 Authorization 由业务服务端重新计算。不要把 Casdoor role 或前端 route guard 当最终权限判断。
- 用户、全局 role 和 identity lifecycle 由 Casdoor/Auth Service 管理；业务系统只保存稳定 identity ID、必要 profile projection 和本地 membership/policy。

## SDK Integration

- 优先复用仓库已有封装 SDK。先从 `package.json` 确认实际包名；可能为 `@hquant/casdoor`、`@nova/casdoor` 或后续重命名，不要因示例名称不同而重复实现 client。
- React 使用 SDK 提供的 `CasdoorProvider`、`useCasdoor`、`useCasdoorCallback` 和 `useRequireAuth`；Vue 使用对应 client entrypoint。业务组件不直接操作 OAuth endpoint。
- Provider config 保持稳定，避免每次 render 创建新对象导致 client 重建。外层 bridge 可以投影出业务需要的 `userId`、`displayName`、`login`、`logout` 和 authenticated API client。
- OAuth callback 必须验证 `state`，保证同一 `code + state` 只交换一次，并在完成后清除 query 中的 `code`、`state` 和 error 参数。
- 登录 URL、signup URL、code exchange 和 refresh 统一通过 Auth Service：

```text
POST /api/apps/{appName}/oauth/authorize-url
POST /api/apps/{appName}/oauth/signup-url
POST /api/apps/{appName}/oauth/token
POST /api/apps/{appName}/oauth/token/refresh
GET  /api/me
```

- redirect URI 必须来自 allowlist，并与 Casdoor application 配置一致。Auth Service 不接受任意外部 redirect URI。
- 默认使用 Authorization Code flow；若 SDK 与 Auth Service 支持 PKCE，则 browser/public client 启用 PKCE。不得把 client secret 发送给 Browser。

## Browser Session

- 所有 API 请求通过一个 authenticated transport 添加 `Authorization: Bearer <accessToken>`；generated client 和手写 client 不得各自维护 token 逻辑。
- `401` 表示 token 缺失、过期或无效，统一触发一次 refresh 或 logout；`403` 表示身份有效但权限不足，不得自动 logout。
- silent refresh 必须 `single-flight`，在过期前刷新并防止多个 tab/request 同时形成 refresh storm。refresh 失败后清理本地 auth state，不循环重试。
- 当前 SDK 可使用 `localStorage`、`sessionStorage` 或 memory。选择 storage 时明确 threat model：`localStorage` 便于跨刷新恢复但扩大 XSS token theft 风险；高敏场景优先 BFF + `HttpOnly`/`Secure`/`SameSite` cookie，或 memory + 短会话。
- 使用 Browser token storage 时配置严格 CSP，禁止把 token 写入 URL、日志、error reporting、analytics、Redux devtools 或持久化 query cache。
- logout 至少清理 access token、refresh token、profile、refresh timer 和 pending OAuth state。是否联动 Casdoor SSO logout 由产品语义明确决定。
- route guard 只改善 UX；服务端 endpoint、SSE、WebSocket 和文件签名接口必须独立鉴权。

## Business API Verification

- Fastify auth plugin 从 Authorization header 提取 Bearer token，调用 `IdentityVerifier`，确认 user active 后再建立 local user projection 和 request context。
- 推荐 port：

```ts
interface IdentityVerifier {
  verifyAccessToken(token: string, signal?: AbortSignal): Promise<{
    identityId: string
    username: string
    displayName?: string
    globalRoles: readonly string[]
    active: boolean
    expiresAt?: Date
  } | null>
}
```

- Auth Service `/api/me` 优先通过 Authorization header 接收 token。若旧服务暂时只支持 `?token=`，将其限制在 compatibility adapter：禁止记录完整 URL，并计划迁移，避免 token 进入 proxy/access log、history 或 tracing attribute。
- 对 Auth Service 设置短 timeout、cancellation 和 bounded retry。无效 token 返回 `401`；Auth Service timeout、网络故障、非法响应返回 `503`，必须 fail closed，不能降级为匿名或信任旧的客户端角色。
- 校验 Auth Service response 的最小结构和长度，不把未验证的 profile object 直接传播到 domain。
- 可使用短时 verification cache 降低 `/api/me` 压力，但 key 使用 token hash，不保存明文；TTL 不超过 token expiry，disabled/forbidden 用户需要明确的 cache invalidation 或足够短 TTL。
- request context 只保存稳定 identity、tenant scope 和本次请求所需 capability；不要把完整 token/profile 复制到多个 decorator。
- SSE 使用普通 Bearer request；WebSocket 使用短时、单用途 collab ticket 或安全 cookie。不得将长期 access token 放在 WebSocket URL query。

## Authorization Model

- Casdoor global role 只用于明确的 platform-level capability，例如 platform admin；企业、空间、文档和资源权限由本地 `authz` port 计算。
- 所有 tenant-owned use case 显式输入 `tenantId`、必要的 `spaceId` 和 principal。repository query 同样携带 scope，不能只在 route 层过滤。
- client 提交的 `userId`、role、tenant、space 和 capability 均不可信；principal 从已验证 token 生成。
- 对不可发现资源统一返回 `404`；对用户知道资源存在但操作被拒绝的明确边界返回 `403`。
- 登录、refresh、logout、管理员 impersonation、权限变更和敏感拒绝进入 security audit，但不记录 token、authorization code 或完整 profile。

## Failure and Testing

- 覆盖 authorize URL、callback state mismatch、重复 callback、token expiry、single-flight refresh、logout cleanup 和跨 tab/session 行为。
- API 覆盖 missing/malformed Bearer、invalid/expired token、inactive user、Auth Service `401/403/5xx`、timeout、invalid JSON 和 schema drift。
- 授权测试至少覆盖同 tenant、跨 tenant、跨 space、admin、普通成员、被禁用用户，以及伪造 client role/userId。
- 确认日志、trace、error envelope 和 URL 中没有 access token、refresh token、code、client secret 或 certificate。

## Review Checklist

- Browser 是否只依赖 wrapped SDK 和 Auth Service，而不是 Casdoor secret/config？
- Authentication 与业务 Authorization 是否有清晰 owner？
- token 是否只通过安全 header/cookie 传播，refresh 是否 single-flight？
- Auth Service 不可用时是否返回 `503` 并 fail closed？
- tenant/space/resource scope 是否进入 use case 和 repository？
- auth failure、audit 和 observability 是否完成 redaction？
