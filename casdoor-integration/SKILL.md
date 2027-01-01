---
name: casdoor-integration
description: Integrate or troubleshoot Casdoor OAuth/OIDC through an existing Auth Service and wrapped browser SDK, including React login, callbacks, refresh, Fastify identity verification, and stable local user mapping. Use for Casdoor or @nova/casdoor integration; preserve the repository's direct OIDC design when it uses one instead.
---

# Casdoor Integration

先确认实际链路与 SDK 公开入口。Casdoor 管理组织、用户、应用和登录 provider；OAuth application 持有 client ID、secret、允许的 redirect URI 和签名配置。业务 API 的项目/设备/会话归属仍由本地授权决定。

接入 Nova 或理解其历史实现时，读取 [references/nova.md](references/nova.md)。一般概念与协议变化以 [Casdoor 官方接入说明](https://casdoor.ai/docs/how-to-connect/overview/) 和 [OAuth 文档](https://casdoor.ai/docs/how-to-connect/oauth/) 为依据。

## 接入边界

- 已有 Auth Service 时，浏览器只配置 appName、Auth Service API base、redirect URI 和 storage policy；业务后端通过 `/api/me` 验证身份。secret、certificate 和 Casdoor 管理 SDK 留在 Auth Service。
- 从 package.json 确认包名与 subpath，React 使用 `@nova/casdoor/client/react` 等浏览器入口，避免导入同时导出 Node/Vue 的聚合入口。检查源码与 dist 是否一致。
- 前后端配置必须对应同一 Auth Service 与 application。核对实际响应结构、Bearer 支持与回调白名单，不把历史请求示例误当成当前服务契约。
- token 优先放 Authorization header。旧服务若只接受 query token，使用显式兼容配置；不要失败后自动把 token 降级放进 URL，避免日志记录带凭据 URL。

## 浏览器会话

- Provider/config 和 authenticated transport 各有唯一 owner。generated REST、手写请求、SSE、凭据加密都读取同一实时 access token。
- callback 要求本标签页保存的 state 与返回 state 完全一致；缺失 state 也应拒绝。并发/StrictMode 重复执行共享同一次 code exchange；完成后删除 OAuth query 和 pending state。
- callback 或 silent refresh 的 loading 不能卸载 callback 页面或工作台。只在身份真正改变时清空 Query cache、释放 SSE/运行投影；不要把 Casdoor user.id 当成本地数据库 UUID。
- refresh 在 SDK 内 single-flight，覆盖 timer、REST 401、SSE 和手动触发。退出/销毁后到达的旧异步响应不能恢复会话。refresh token 缺失或刷新失败后清理会话，403 不触发退出。
- 根据产品选择 memory、sessionStorage 或 BFF cookie。memory 页面刷新后需重新登录；sessionStorage 可恢复本标签页且减少跨标签页 refresh-token 竞争；localStorage 需要额外协调跨标签页刷新。storage 不应进入业务 Query cache、日志或偏好持久化。
- 测试 StrictMode mount/cleanup/mount、短 TTL、过期页面恢复、退出中刷新、重复 callback 和缺失/不匹配 state。不要把生产 dev bypass 暗中打开。

## 后端身份

- 窄 adapter 校验 Auth Service 用户响应并返回稳定 identity ID、展示名、已启用角色和 active；无效 token/禁用用户为 401，网络/超时/非法 JSON/schema 为 503，拒绝访问且不伪装为匿名。
- 设有限 timeout，禁止把原始上游 body、fetch error URL 或 token 写入错误消息。若使用 cache，键为 token hash、TTL 不超 token 到期；缓存 provider identity 而非可长期覆盖本地 active 状态的 principal。
- 本地用户通过唯一 identity_id 原子创建/更新，重复和并发请求复用同一 local user UUID。资料同步不能重新启用本地封禁用户。Casdoor isForbidden/isDeleted 同样拒绝。
- 只有验证后的全局管理员标志或启用的明确 admin role 可授权平台管理 API；资源 owner scope 使用服务端 principal.localUserId，拒绝客户端伪造的角色/owner。
- API token 与 Runner 设备 token 独立。健康检查公开，REST/SSE/附件/管理 API 保持各自鉴权。

## 验收

统一完成 SDK/前端/后端行为测试与实际项目的 typecheck/build。用可控 Auth Service stub 验证成功身份、401/403/503、超时与损坏响应、并发映射和跨用户拒绝；可用时运行浏览器登录回调与刷新检查。真实 SSO 需要实际帐号和已登记 redirect URI，清楚区分模拟验证与真实环境验收。同步环境示例、迁移和部署预检。
