# MinIO Private Object Storage

本能力适用于使用自托管 MinIO 提供 S3-compatible private object storage。业务数据库保存 object identity、ownership 和 lifecycle state；MinIO 保存 binary object。presigned URL 是短期 capability，不是持久化业务标识。

## Fixed Connection Configuration

以下为用户指定的统一接入配置。Python、Go、TypeScript 服务端使用同一组环境变量；本地测试统一使用 `send` bucket：

```dotenv
MINIO_ENDPOINT=minio.8and1.cn
MINIO_PORT=80
MINIO_USE_SSL=false
MINIO_BUCKET=send
```

- `MINIO_ENDPOINT` 仅为 hostname，不带协议、端口、bucket 或路径。公开 S3 API origin 为 `http://minio.8and1.cn`，`:80` 可由 SDK 按标准端口省略；它不是 MinIO Console 地址。
- 本地测试也连接此域名并使用 `send`，不自行回退到 `localhost:9000`、容器 hostname 或其他测试 bucket。生产 bucket 由实际部署明确配置，不因本地测试约定强制命名为 `send`。
- `MINIO_ACCESS_KEY`、`MINIO_SECRET_KEY` 由服务端环境或 secret manager 提供，本文不设默认值；缺失时启动失败。它们不进入前端环境变量或 bundle。
- 在配置边界将 `MINIO_PORT` 解析为整数、`MINIO_USE_SSL` 解析为布尔值；字符串 `"false"` 必须得到 `false`，不能使用字符串真值判断。
- 签名客户端使用上述浏览器可访问的域名和协议。保留 SDK 返回的完整 URL，不追加路径、不重编码签名 query、不替换 host/port/scheme，也不根据业务 API 的协议自动升级到 HTTPS。
- 此配置固定为 HTTP。浏览器直传联调使用 HTTP 前端页面；HTTPS 页面向此 HTTP endpoint 发起 `fetch`/XHR 会被 mixed content 策略阻止，CORS 不能解除该限制。需要 HTTPS 前端时，先明确提供 HTTPS 的 MinIO 公网入口并调整签名配置，再重新签名。

## System Boundary

```text
Browser -> Business API: request upload ticket
Business API -> authorization + object record(PENDING)
Business API -> StoragePort: server-side presigned PUT/multipart ticket
Business API -> Browser: upload URL + method + required headers + expiry
Browser -> http://minio.8and1.cn: PUT bytes directly to signed URL
Browser -> Business API: complete upload
Business API -> HEAD/checksum/size/type verification -> object record(READY)

Browser -> Business API: request download
Business API -> authorization -> StoragePort -> short-lived presigned GET
```

- domain/application 依赖 `ObjectStorage` port，不直接依赖 MinIO SDK、bucket、endpoint 或 presigned URL 格式。
- MinIO adapter 负责 S3 operation、signing、streaming、metadata、provider error mapping 和 endpoint configuration。
- 涉及 Web 上传时，三种服务端语言统一执行 authorization 和签名；文件 bytes 由 Browser 直接发往 MinIO 域名，不通过业务 API 或开发服务器代理转发。
- Browser 永远不获得 MinIO access key/secret key，也不能自行决定 bucket、object key、tenant prefix 或签名 TTL。
- 数据库保存 `objectId`、tenant/space/owner、bucket/key、size、media type、checksum、ETag/versionId、status 和 retention metadata。业务表引用 `objectId`，不保存 presigned URL。

## Storage Port

按实际用例保持接口最小。企业文件能力通常需要：

```ts
interface ObjectStorage {
  createUpload(input: UploadIntent, signal?: AbortSignal): Promise<UploadTicket>
  completeUpload(input: CompleteUpload, signal?: AbortSignal): Promise<StoredObject>
  put(input: ServerUpload, signal?: AbortSignal): Promise<StoredObject>
  createDownload(input: ObjectHandle, signal?: AbortSignal): Promise<DownloadTicket>
  stat(input: ObjectHandle, signal?: AbortSignal): Promise<ObjectMetadata | null>
  delete(input: ObjectHandle, signal?: AbortSignal): Promise<void>
}
```

- `UploadTicket`/`DownloadTicket` 可包含短时 URL、method、required headers 和 expiry；domain 不解析 URL。
- `ObjectHandle` 使用系统生成的 opaque key。推荐包含业务隔离前缀，例如 `tenants/{tenantId}/spaces/{spaceId}/{objectId}`，但授权仍依赖数据库与服务端检查，prefix 不是安全边界。
- 原始 filename 存在数据库或安全 metadata，仅用于展示和 `Content-Disposition`。不要直接拼接到 object key；只保留经过 allowlist 的短 extension（若确有格式识别价值）。
- MIME type、extension 和 Browser header 都不可信；在 complete/processing 阶段进行内容探测和 policy validation。

## Python / Go / TypeScript Adapters

保留上述 `ObjectStorage` 作为业务边界，按各语言惯用方式实现 adapter；无需再定义另一套同义存储服务或在业务代码中调用 SDK。新接入优先使用以下官方 SDK，版本沿用项目依赖与 lockfile。

| 服务端语言 | 使用的包 | 客户端与固定配置映射 | 签名 TTL 类型 |
| --- | --- | --- | --- |
| Python | PyPI `minio`；客户端 `minio.Minio` | `endpoint` 由 hostname 与 port 组成 `minio.8and1.cn:80`；`secure=false`；凭据映射到 `access_key` / `secret_key` | `datetime.timedelta`，由统一的秒数配置转换 |
| Go | `github.com/minio/minio-go/v7`；凭据包 `github.com/minio/minio-go/v7/pkg/credentials` | `minio.New` 的 endpoint 为 `minio.8and1.cn:80`；`minio.Options` 中 `Secure=false`；`Creds` 使用 `credentials.NewStaticV4` 加载环境凭据 | `time.Duration`，从秒数显式换算，避免纳秒误用 |
| TypeScript / Node.js | npm `minio`；客户端 `Client` | `endPoint=minio.8and1.cn`、`port=80`、`useSSL=false`；凭据映射到 `accessKey` / `secretKey` | 整数秒 |

三种语言都从 `MINIO_BUCKET` 读取 bucket；本地测试值统一为 `send`。不要将 bucket 放进 SDK endpoint。客户端仅在服务端创建并复用。

| `ObjectStorage` 能力 | Python `minio` | Go `minio-go/v7` | TypeScript `minio` |
| --- | --- | --- | --- |
| `createUpload`：签发单对象 PUT ticket | `presigned_put_object` | `PresignedPutObject` | `presignedPutObject` |
| `createDownload`：签发 GET ticket | `presigned_get_object` | `PresignedGetObject` | `presignedGetObject` |
| `stat`：读取对象 metadata | `stat_object` | `StatObject` | `statObject` |
| `completeUpload`：校验并完成业务状态 | `stat_object` + 业务校验与 DB 状态更新 | `StatObject` + 业务校验与 DB 状态更新 | `statObject` + 业务校验与 DB 状态更新 |
| `put`：服务端生成文件或 Worker streaming upload | `put_object`；本地文件可用 `fput_object` | `PutObject`；本地文件可用 `FPutObject` | `putObject`；本地文件可用 `fPutObject` |
| `delete`：删除对象 | `remove_object` | `RemoveObject` | `removeObject` |

- Python：官方 SDK 是同步客户端；异步 Web handler 中涉及 SDK I/O 时通过框架线程池执行，避免阻塞事件循环。按进程创建和复用 client，不跨进程共享实例；SDK 异常在 adapter 内转换为稳定业务错误。
- Go：SDK 调用传递请求或 Worker 的 `context.Context`，统一管理 timeout/cancellation；签名结果为 `*url.URL`，在 adapter 边界转为 ticket 的字符串。通过 `minio.ToErrorResponse` 等 SDK 错误信息分类，业务层不依赖 provider error。
- TypeScript：沿用参考服务使用的 npm `minio` 和 `Client`，在服务端 adapter 中使用 Promise/`await`。连接、timeout 和错误转换集中管理，不为每次签名创建 client，也不把 SDK 导入浏览器 bundle。
- `completeUpload` 不是 SDK 自带的“文件已经可用”操作：三种语言都必须读取实际 object metadata，并按相同规则校验 ownership、size、checksum 和业务状态；multipart 的协议完成与业务 READY 状态分开处理。
- 普通 presigned PUT 不会因为 SDK 的服务端 `put` 方法支持 multipart 就自动变为浏览器分片上传。需要 multipart 时，在同一 adapter 中管理 upload ID、逐 part 签名、complete/abort，Browser 仍直接向 MinIO 上传每个 part。

SDK 方法与参数以官方 [Python API](https://github.com/minio/minio-py/blob/master/docs/API.md)、[Go API](https://github.com/minio/minio-go/blob/master/docs/API.md)、[JavaScript API](https://github.com/minio/minio-js/blob/master/docs/API.md) 为准。

## Browser Direct Upload Contract

三种服务端实现对前端提供相同 ticket 和状态语义：

1. Browser 向业务 API 提交 filename、declared size、media type 及业务资源标识；API 校验身份、所属空间、配额和上传权限，生成 object ID/key，记录 `PENDING`。不接受 Browser 指定 bucket、完整 key、endpoint 或 TTL。
2. 服务端调用 `createUpload`，返回 `objectId`、`uploadUrl`、`method=PUT`、`requiredHeaders`、`expiresAt`。其中 `uploadUrl` 是 SDK 为 MinIO 域名生成的绝对 URL；前端不拼接 bucket/key，也不把业务 API origin 加在 URL 前。
3. Browser 直接对该 URL 发送 `PUT`，body 为原始 `File`/`Blob` bytes。普通上传使用原生 `fetch`；需要上传进度时使用原生 `XMLHttpRequest`。前端无需 MinIO/AWS SDK，也不执行签名。
4. 直传使用独立 HTTP 调用，避免业务 API 的 baseURL 和拦截器改写 URL、注入业务 `Authorization` 或携带业务 cookie。按 ticket 发送 required headers；不要使用 `FormData`、JSON/base64 包装或 `no-cors`，也不要手动设置浏览器管理的 `Host`/`Content-Length`。
5. Browser 确认 MinIO 返回 2xx 后，以 `objectId` 请求业务 API 完成上传；服务端从自身记录取回 bucket/key，执行 `completeUpload`，校验通过后标记 `READY`。需要下载时再调用 `createDownload`，重新授权并签发 GET ticket。

- 沿用参考实现“服务端签名 + 浏览器 XHR PUT 原始文件”的主流程；不照搬其 `normalizeUrl` / `MINIO_URL_SCHEME=auto` 协议改写，也不因参考签名接口同时返回 GET URL 就绕过 READY/下载授权检查。
- 声明 size 的签名前检查不能约束实际 PUT body，必须在完成阶段验证实际大小。`Content-Type` 若未参与签名也只是声明信息，不代表内容已经可信。

### CORS and Public Endpoint

- 在 MinIO/S3 公网入口配置 CORS，按实际前端 origin（包含协议和端口）授权，涵盖本地测试 origin。仅在业务 API 配置 CORS 不能解决 Browser -> MinIO 的跨域请求。
- 允许 `PUT`，并按读取需求允许 `GET`/`HEAD`；入口需正常响应浏览器 `OPTIONS` 预检。允许 headers 覆盖实际发送的 `Content-Type` 及 ticket 要求的 checksum/`x-amz-*` headers；需要前端读取 `ETag` 或 version header 时显式 expose 相应响应头。
- 由部署版本支持的全局或 bucket CORS 机制配置，必要时由反向代理处理；不要假定所有 MinIO 版本都实现相同的 bucket CORS API。反向代理保留签名所需的 Host、原始路径和 query，避免重定向到 Console、内部域名或另一协议。
- CORS 与对象授权分别验证：允许跨域不等于 anonymous bucket access，`send` 仍保持 private。HTTP/HTTPS mixed content 的限制见固定配置，不使用 URL 字符串替换规避。

跨域配置参考 [MinIO CORS](https://docs.min.io/aistor/administration/cors-configuration/)；浏览器的协议限制参考 [MDN Mixed content](https://developer.mozilla.org/en-US/docs/Web/Security/Defenses/Mixed_content)。

## Upload Flows

- 所有 Web 文件上传统一 direct-to-MinIO，API 负责 authorization、ticket、complete verification，不中转 bytes。`put` 留给服务端生成文件和 Worker，不作为浏览器小文件的另一条上传路径。
- 推荐两阶段状态：`PENDING -> READY`，失败为 `FAILED/QUARANTINED`。只有完成 `HEAD`、size、checksum、media policy 和 ownership 检查后才标记 READY。
- upload presigned URL 默认约 10 分钟，download 默认约 5 分钟，并按网络环境配置为完成操作所需的最短时间。不要默认签发 7 天 URL。
- 限制 declared size、actual size、part count、filename length、metadata size 和 tenant quota。large object 使用 multipart upload，记录 upload ID，并清理 abandoned multipart upload。
- 需要完整性时要求 checksum；ETag 不能在所有 multipart/encryption 情况下等同于内容 MD5。
- `Content-Type`、checksum、SSE header 等参与签名时，ticket 必须把 required headers 返回给 client，client 不得随意变更。
- user retry 应创建新 ticket 或复用仍有效的 upload intent；complete operation 使用 idempotency，避免重复创建业务附件。

## Download and Delivery

- 每次 download 前重新校验 tenant/space/resource capability，再签发短期 GET。不要把旧 presigned URL 缓存在数据库或长期暴露给前端。
- 默认 bucket 保持 private，禁止 anonymous read/list。公开资源需要独立 bucket/prefix、明确 public policy 和发布流程。
- 对下载设置安全 `Content-Disposition`。HTML、SVG、脚本、可执行文件和未知格式默认 attachment；若允许 inline preview，使用隔离 origin、严格 CSP 和经过处理的派生文件。
- Range request、streaming 和 CDN/reverse proxy 只有在真实需求存在时启用，并保持 authorization 与 cache key 不泄漏 tenant 数据。
- SDK signing endpoint 使用固定配置中的浏览器可访问 public S3 endpoint。不要根据 `Referer`、`X-Forwarded-Proto` 或业务 API 协议修改 presigned URL 的 scheme/host；通过明确的 MinIO、DNS 或 reverse proxy 配置解决 external URL。

## Bucket and Key Strategy

- 默认使用少量按 data class/environment 划分的 bucket，并在 key 中包含 tenant/space/object ID；不要默认每个 tenant 一个 bucket，除非 policy、retention、KMS 或运维隔离确实要求。
- production bucket、IAM policy、versioning、lifecycle、quota、replication 和 encryption 由 deployment provisioning 管理。应用 runtime credential 不应拥有 `makeBucket` 或 admin 权限。
- 本地测试检查 `send` bucket 存在与必要权限。仅在明确授权管理 bucket 的本地 provisioning 中执行 `ensureBucket()`，不对共享域名使用应用 runtime credential 自动建桶；production 同样在 startup/readiness 检查，缺失时 fail fast。
- object key 不包含 `..`、反斜杠、控制字符、未规范化 user path 或敏感信息。不要允许 client 提供完整 key。
- overwrite 必须是明确语义。默认每次上传生成新 object ID；需要版本历史时启用 bucket versioning 并保存 `versionId`。

## Security and Compliance

- 使用独立 application service account 和 least-privilege IAM policy，只授予指定 bucket/prefix 所需的 Get/Put/Delete/Multipart 操作。root credential 不进入应用。
- 本文固定联调配置使用 HTTP；其他生产部署应使用 TLS，并同步调整公开入口与签名配置，不能在固定 HTTP 配置下静默改写 URL。access key、secret key 和 KMS credential 进入 secret manager，不写入 repo、日志、error、health response 或 client bundle。
- 敏感数据启用 server-side encryption；更高隔离需求使用 KMS/per-bucket key。需要防误删或合规留存时结合 versioning、Object Lock/WORM 和 retention policy。
- upload 进入 quarantine prefix/state，异步执行 malware scan、archive bomb 检查、media decode 和 DLP（按业务风险）；扫描通过后才可被其他用户下载或进入 RAG/index pipeline。
- 删除遵循业务 retention：先改变数据库状态并通过 outbox/Worker 删除 object；处理 DB 成功但 object delete 失败的 retry 和 reconciliation。
- bucket lifecycle 清理 PENDING orphan、abandoned multipart、临时派生文件和过期 version，但规则必须与审计、法律保留和恢复要求一致。

## Reliability and Operations

- MinIO client 复用连接并由 adapter/plugin 统一创建。所有 operation 设置 timeout、cancellation 和分类错误；只对幂等或已保护操作执行 bounded retry。
- readiness 检查关键 bucket 和必要权限，但避免频繁写测试对象。dependency failure 返回稳定 `STORAGE_UNAVAILABLE/503`，错误响应不暴露内部 endpoint 或原始 SDK error；正常 ticket 中包含公开 MinIO endpoint 与对象定位信息是直传协议的一部分。
- metric 至少包含 operation、status class、latency、bytes 和 retry；tenant/object key 不作为高基数 label。log 使用 objectId/requestId，敏感 filename 和 presigned query 默认 redaction。
- 对数据库 READY object 与 MinIO object 定期 reconciliation，处理 orphan object、missing object、stuck PENDING 和 incomplete multipart。
- 容量规划包含 usable capacity、erasure coding overhead、versioning、replication、temporary upload、growth rate 和 recovery window，不按原始磁盘容量直接承诺配额。

## Testing Strategy

- unit test 验证 opaque key、tenant/space prefix、safe extension、TTL、required headers、error mapping 和不记录 signed query。
- contract/integration test 使用真实 MinIO container，覆盖 presigned PUT/GET、HEAD、multipart、checksum、versionId、delete、bucket policy 和 TLS/proxy external URL。
- 本地接入联调统一使用固定域名、HTTP/80 与 `send` bucket，覆盖业务 API 获取 ticket -> Browser 跨域 PUT 原始文件 -> complete -> 授权 GET 的完整链路；测试隔离使用独立 object prefix，不切换 bucket。容器仅用于隔离 contract test，不替代此联调配置。
- 使用真实浏览器验证 CORS 预检、required headers、上传进度/取消及 HTTP 页面直传；单独核对 HTTPS 页面连接 HTTP endpoint 的 mixed content 行为。仅用 curl/SDK 上传成功不能证明浏览器可用。
- authorization test 覆盖跨 tenant/space/object 猜测、过期 ticket、篡改 key、篡改 content headers、重复 complete 和 inactive owner。
- failure test 覆盖 MinIO timeout、partial upload、DB commit failure、scan failure、delete retry、orphan reconciliation 和 shutdown。
- 验证 production credential 无 bucket admin 权限、bucket 无 anonymous access、log/trace 不包含 secret 或完整 presigned URL。

## Review Checklist

- Python/Go/TypeScript 是否使用约定 SDK、正确的 TTL 类型，以及同一 `ObjectStorage` 业务语义？
- 是否使用 `MINIO_ENDPOINT=minio.8and1.cn`、`MINIO_PORT=80`、`MINIO_USE_SSL=false`，且本地测试统一为 `MINIO_BUCKET=send`？
- Web 上传是否统一服务端签名、Browser 直接向 MinIO 域名 PUT bytes，并配置该入口的 CORS？
- 数据库是否保存 object handle 和 lifecycle，而不是 presigned URL？
- upload/download 是否在签名前重新执行服务端 authorization？
- object key 是否 opaque、server-generated，并包含必要 tenant/space scope？
- direct upload 是否有 complete verification、quota、checksum 和 quarantine？
- production bucket 是否由 provisioning 创建，application credential 是否 least privilege？
- external endpoint、TLS 和 reverse proxy 是否正确，而不是运行时改写 signed URL？
- versioning、lifecycle、encryption、retention、delete retry 和 reconciliation 是否符合数据等级？
