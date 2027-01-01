# 安全检查清单

逐项核对，每条给出「证据 → 影响 → 修复」。检查对象以 Web 全栈(Fastify/React)与 Electron 桌面应用为主，其他栈同理适用。

## 1. 密钥与凭据

- [ ] 仓库无硬编码密钥：扫描 `.env` 是否入库、git 历史是否泄漏(`git log -p` 或 secret-scanning)。
- [ ] `.env.example` 只含键名不含真值；真值仅存于部署环境或用户本机。
- [ ] API Key(Ark/OpenAI/S3 secret)只存在于受信层：服务端 env 或 Electron 主进程 safeStorage；前端产物、渲染进程、日志、错误响应中不可见。
- [ ] 第三方凭据按最小权限发放：对象存储子账号只允许指定 bucket 与动作；轮换与吊销流程明确。
- [ ] 客户端可反编译(桌面/小程序)：不把只能服务端做的校验下沉到客户端。

## 2. 认证与会话

- [ ] 密码存储用自适应哈希(bcrypt/argon2)，禁止 md5/sha 裸列。
- [ ] 会话/令牌：过期时间、刷新轮换(refresh token 重用检测)、退出即服务端失效；JWT 固定算法并校验 `exp/iss/aud`，禁止接受 `alg: none`。
- [ ] OAuth/OIDC：state 校验防 CSRF、nonce 校验 id_token、redirect URI 精确白名单(不做前缀匹配)、`access_token` 走 header 不进 URL。
- [ ] 登录接口防暴力：按账号+IP 限流、失败计数、验证码或锁定策略；错误信息不区分"用户不存在/密码错误"。

## 3. 授权与越权

- [ ] 每个数据访问点都做对象级校验：`WHERE id = :id AND owner_id = :current_user`，不能只靠前端隐藏入口。
- [ ] 水平越权：遍历他人资源 ID(订单、项目、文件 key)的请求是否 403/404。
- [ ] 垂直越权：普通用户调用管理接口是否在服务端中间件层被拒，而不是只藏菜单。
- [ ] 文件下载/预览接口同样过权限，不可猜测 URL ≠ 安全(object key 随机化只是纵深防御)。
- [ ] IPC(桌面)：所有 handler 校验调用来源与入参 schema，渲染层拿不到超权通道。

## 4. 输入与注入

- [ ] SQL 全部参数化/ORM，动态列名与排序字段用白名单映射。
- [ ] Shell/ffmpeg 调用用参数数组，不拼接字符串；文件名与字幕路径做转义。
- [ ] 模板/HTML 输出默认转义，用户内容富文本走白名单 sanitize；`dangerouslySetInnerHTML`/`v-html` 逐个复核。
- [ ] SSRF：URL 由用户提供时(抓取、webhook、presign 来源)限制协议与目标网段，禁止内网与元数据地址。
- [ ] 反序列化/上传文件名：路径穿越(`../`)清洗，zip 解压防 zip-slip。
- [ ] CORS 凭据模式禁止 `Origin: *`；生产环境不用通配符。

## 5. 上传与对象存储

- [ ] 服务端校验 magic bytes，不只信扩展名与 MIME；大小上限在网关与后端双重限制。
- [ ] 上传目录/前缀隔离，存储端不可执行；公共读桶只放必要资源，用户数据私有 + presigned URL 短时效。
- [ ] 图片处理(sharp/gd)先限制像素与格式，防 decompression bomb。

## 6. 网络与响应头

- [ ] 全站 HTTPS 与 HSTS；HTTP 明文只允许重定向。
- [ ] 安全头：CSP(桌面与 Web 都配)、X-Content-Type-Options、帧选项、Referrer-Policy。
- [ ] 错误响应不回显堆栈、SQL、内部路径与依赖版本；生产关详细日志路由。
- [ ] Cookie：`HttpOnly/Secure/SameSite=Lax|Strict`，会话 Cookie 不加长期 `Max-Age`。

## 7. 依赖与供应链

- [ ] 锁文件入库、CI 固定依赖源；定期 `npm audit`/等价工具，高危依赖评估升级。
- [ ] 构建脚本(preinstall)与来源可疑包审查；typosquatting 检查(如 `lash` vs `lodash`)。
- [ ] 镜像与二进制分发(ffmpeg、node runtime)校验哈希。

## 8. 日志与数据

- [ ] 日志脱敏：Authorization、Cookie、密码、token、身份证/手机号打码。
- [ ] 不记录完整敏感 URL query；审计日志本身防篡改且不含明文凭据。
- [ ] 用户数据导出/删除通道符合合规要求。

## 9. Electron 专项

- [ ] `contextIsolation: true`、`nodeIntegration: false`、`sandbox: true`，webPreferences 显式写出。
- [ ] preload 白名单暴露，禁止透传 `ipcRenderer` 与 `require`；主进程校验 IPC 入参。
- [ ] 不加载远程内容进特权窗口；`will-navigate`/`setWindowOpenHandler` 拦截外链与跳转。
- [ ] 自定义协议只服务本地白名单路径；禁用 `allowRunningInsecureContent`。
- [ ] 自动更新走 HTTPS 源并校验签名；安装包 Windows 签名、macOS 公证。

## 10. AI 生成服务专项

- [ ] 提示词注入：用户内容拼入 prompt 前限定分隔与长度，产物只作展示不作指令执行。
- [ ] 成本滥用防护：按用户限次/限额度，异步任务队列有并发上限与退避，防脚本刷单烧钱。
- [ ] 产物 URL 时效：远端 URL 及时落地本地，日志不长期留存可访问链接。
- [ ] 人脸与敏感内容合规：遵守平台限制与"AI 生成"标识要求。

## 评级参考

- **高危**：可直接导致账户接管、数据泄露、任意代码执行、资损(如越权改单、密钥外泄)。
- **中危**：需要前置条件或用户交互才能利用(CSRF、存储型 XSS、可枚举 ID)。
- **低危**：信息泄漏、加固缺失、最佳实践偏差。
