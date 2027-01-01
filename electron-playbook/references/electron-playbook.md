# Electron 工程实践

通用桌面应用规程；文中 arkClient/方舟等命名保留为示例，替换为实际业务服务即可。

## 1. 技术栈与项目结构

推荐:electron-vite(开发/构建)+ electron-builder(打包)+ TypeScript 全栈 + React/Vue(渲染层)+ better-sqlite3(项目数据)+ ffmpeg-static(媒体合成)+ electron-log(日志)+ electron-updater(自动更新)。

```
app/
├── src/
│   ├── main/               # 主进程
│   │   ├── index.ts        # 窗口生命周期、app 事件
│   │   ├── ipc/            # 各域 handler(gen/store/project/export)
│   │   ├── services/
│   │   │   ├── arkClient.ts      # 方舟 API 封装(唯一持有密钥处)
│   │   │   ├── taskQueue.ts      # 生成任务队列(并发/重试/退避)
│   │   │   ├── downloader.ts     # 产物下载落盘(URL 时效!)
│   │   │   ├── media.ts          # ffmpeg:拼接/字幕/混音(跑在 utilityProcess)
│   │   │   └── settings.ts       # safeStorage 加密配置
│   │   └── db/             # sqlite schema + repo(projects/episodes/shots/assets/tasks)
│   ├── preload/index.ts    # contextBridge 暴露类型化 API
│   ├── renderer/           # UI(纯前端,无 Node 能力)
│   └── shared/types.ts     # IPC 通道名 + payload 类型,三端共用
└── electron-builder.yml
```

## 2. 安全基线(不可妥协)

- `contextIsolation: true`、`nodeIntegration: false`、`sandbox: true`(默认值,显式写出);不加载远程 URL,不用 `<webview>`。
- **API Key**:用户在设置页输入 → 主进程 `safeStorage.encryptString` 加密后落盘;所有生成请求由主进程发出,渲染进程只见任务状态与产物路径。日志与错误信息脱敏(不回显 Authorization 头)。
- preload 用 `contextBridge.exposeInMainWorld` 暴露**白名单方法**(逐通道注册,不暴露通用 `ipcRenderer.send`);IPC 入参在主进程校验(zod/手写守卫),不信任渲染层数据。
- CSP 写进 HTML meta;本地媒体用自定义协议(`app://` 经 `protocol.handle`)或 `file://` 白名单,避免 `allowRunningInsecureContent`。

## 3. IPC 与任务事件模型

- 请求-响应用 `ipcRenderer.invoke` ↔ `ipcMain.handle`;进度推送用 `webContents.send`(任务状态机 `queued → running → succeeded/failed/expired` 逐状态广播,渲染层只读展示)。
- 通道命名与 payload 全部定义在 `shared/types.ts`,如:

```ts
export const IPC = {
  genSubmitImage: "gen:submit-image",     // (req: ImageGenRequest) => { taskId }
  genSubmitVideo: "gen:submit-video",
  genTaskEvent: "gen:task-event",         // push: TaskEvent { taskId, status, progress?, result?, error? }
  projectList: "project:list",
  exportTimeline: "export:timeline",
} as const;
```

- 应用退出/崩溃恢复:任务表持久化在 sqlite,启动时把 `running` 态任务用任务 ID 向方舟查询接口**核对真实状态**(而非直接标失败),再更新 UI——状态即事实。

## 4. 生成任务队列(主进程)

- 并发上限可配(图片、视频分开计,视频建议 2–3 并发防限流);令牌桶 + 429 指数退避。
- 每个任务落库:请求参数快照(含模型 ID、分辨率、时长)、taskId、状态、产物本地路径、usage(计费记账)。
- 产物下载:`session.defaultSession` 或 fetch 流式下载,写临时文件 → 校验大小/可解码 → 原子改名进项目目录;失败自动重下(图片 URL 24h、视频 7d 时效内)。
- 重试策略按错误分类(见 `ark-api-reference.md` 第 3 节):参数错不原样重试,限流退避,5xx 重试 ≤2 次。

## 5. 媒体处理

- ffmpeg 放 `utilityProcess.fork`(或 worker)执行,绝不阻塞主进程;`ffmpeg-static` 取二进制路径,打包时 asarUnpack。
- 常用操作:按分镜表 concat 粗剪(`-f concat -safe 0`)、字幕烧录(`subtitles=` filter,注意 Windows 路径转义)、BGM/配音混音(`amix`)、封面帧抽取、gif 预览。
- 时间线导出参数固化成预设(9:16 1080×1920、H.264、AAC、码率档位),用户只选档位。
- 视频预览:渲染层 `<video>` 播本地文件即硬件加速;素材库大列表用虚拟滚动,缩略图懒加载(生成时顺手抽帧存 256px webp)。

## 6. 存储

- sqlite(better-sqlite3,同步 API 在主进程足够快;注意原生模块 rebuild:electron-rebuild 或 electron-builder install-app-deps)。
- 目录约定:`app.getPath("userData")/projects/<projectId>/` 下分 `assets/`(设定图、关键帧)`shots/`(镜头视频)`exports/`(成片)`db.sqlite`;userData 只放全局设置与库文件,项目内媒体走用户可选的工作目录(方便备份/迁移)。
- 设置项(并发数、默认分辨率、水印开关、API Key 密文)用 electron-store 或 sqlite kv 表。

## 7. 打包与发布

- electron-builder:Windows `nsis`(含 ffmpeg 等 asarUnpack 资源)、macOS `dmg`(注意 arm64/x64 双架构或 universal);原生依赖(better-sqlite3)确认 prebuild 或本地 rebuild。
- 签名与公证(Windows 代码签名证书 / macOS notarization)按需;自动更新用 electron-updater + 通用服务器或 GitHub Releases。
- 版本号语义化,更新日志进安装包;首启引导里含 API Key 配置步骤与费用提示。

## 8. 开发调试清单

- `electron-vite dev` 热重载;主进程日志 electron-log 落文件(`userData/logs`),渲染层错误经 IPC 汇总回主进程记录。
- 联调方舟 API:先用 curl/脚本验证 Key 与模型开通状态,再进应用;网络失败区分 DNS/代理/401/429,错误提示给用户可行动信息("API Key 无效,请到设置页检查")而非裸堆栈。
- 性能:启动时间、素材库滚动帧率、导出 3 分钟成片的耗时作为回归基线。
