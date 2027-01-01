# Nova 的历史契约与当前接入

学习来源（2026-11-01）：

- SDK：`E:/Project/my-project/nova/packages/casdoor/src/client/{core,react,storage}.ts` 与 `src/types.ts`。
- 历史项目：`E:/Project/nova-master/nova-master/apps/agent-web-ui/src/auth/provider.tsx`、`pages/callback.tsx`；`apps/agent-server/src/app/auth-service.ts`、`app/plugins/auth.ts`。
- 当前应用：`E:/Project/my-project/nova/apps/nova-client`、`apps/nova-server`、`apps/model-console`。`nova-dsh` 工作区只有技能和仓库残留，不是当前应用源码。

## 已观察到的服务契约

Auth Service origin 为 `https://auth.8and1.cn`，浏览器 API base 为 `https://auth.8and1.cn/api`，application 为 `nova`。地址与 appName 是项目配置，不是所有 Casdoor 部署的常量。

| 操作 | Auth Service API | 输入/输出 |
| --- | --- | --- |
| 登录 URL | POST `/api/apps/{appName}/oauth/authorize-url` | `{redirect_uri,state}` → `{url}` |
| 注册 URL | POST `/api/apps/{appName}/oauth/signup-url` | 同上，另有 enable_password |
| 回调交换 | POST `/api/apps/{appName}/oauth/token` | `{code,state}` → `{token,user}` |
| 刷新 | POST `/api/apps/{appName}/oauth/token/refresh` | `{refresh_token}` → TokenResponse |
| 验证当前用户 | GET `/api/me` | `{user:{id,name,displayName,roles,isAdmin,isGlobalAdmin,isForbidden,isDeleted,...}}` |

历史后端通过 `?token=` 调用 `/api/me`。这证明 query 兼容路径曾被使用，不能证明服务支持 Bearer；新接入应核实或提供显式兼容模式。历史项目用 `user.id` 作为 casdoorId。新版稳定 identityId 同样采用该 ID，经 users.identity_id 唯一映射为本地 UUID，不拼接 owner 或把 id 当成本地 UUID。

历史前端使用 localStorage，prefix 实际由 SDK 拼为 `${prefix}${appName}_`；仅从 `nova_access_token` 手工读取会读错。新 transport 应调用 SDK token getter，不复制拼键规则。

## 不应继承的缺口

历史 SDK 只在 saved state 存在时比较，允许无 pending state 的 callback；refresh 也没有统一并发 owner。当前前端桥接还存在 loading 导致子树卸载的风险：handleCallback 首先设置 isLoading，页面随后被卸载，完成后又重新挂载并重复消费 code。Provider 必须保留子树，避免这一循环。

model-console 原先在 Vite DEV 自动注入固定管理员 token，且 mutator 单独读 localStorage。真实 Casdoor 开发联调应显式选择 auth mode，SDK 与 mutator 共享当前 token。生产构建不得启用开发身份。

## 运维边界

- 回调为各 UI origin 下 `/callback`；两个 UI 均须登记白名单。
- 浏览器直接请求 Auth Service 需要 CORS 允许对应 origin；业务 API/SSE 可同源代理。
- SDK 通过 dist 导出，改源码后先 build Casdoor，再验证消费者。
- Nova 的业务后端使用 `@nova/casdoor/server/auth-service` 的 `createAuthServiceClient` / `verifyAccessToken`；该入口负责 HTTP、超时、schema 和角色投影，返回 `{identityId,displayName,roles,active}`。`AuthServiceError` 的 INVALID_TOKEN 映射 401，UNAVAILABLE/INVALID_RESPONSE 映射 503。不要再在业务应用复制 `/api/me` 请求和响应 schema。旧 `/server` 的 CasdoorServer 面向直接持有管理凭据的 Auth Service。
- 本地 users 的 unique identity_id 迁移应前向新增；存在重复历史身份时先查归属再人工合并，不能任意删用户导致业务资源换 owner。
- Node.js 访问真实 Auth Service 返回 `CERT_HAS_EXPIRED`，证书链中存在过期证书。先修复服务端证书，再验收 Bearer 支持、回调 allowlist 或帐号登录；不要绕过 TLS 或把本地 stub 通过描述成真实 SSO 成功。
