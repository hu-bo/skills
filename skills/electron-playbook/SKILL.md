---
name: electron-playbook
description: Electron 桌面应用工程实践与安全基线。覆盖 electron-vite + electron-builder 项目结构与技术栈、主进程任务调度与生成任务队列、contextBridge 类型化 IPC、safeStorage 密钥加密、contextIsolation/sandbox/CSP 安全配置、better-sqlite3 本地存储、ffmpeg 媒体合成(utilityProcess)、打包签名公证与 electron-updater 自动更新、性能与调试清单。当用户要求"开发/调试 Electron 桌面应用、初始化 Electron 脚手架、设计主进程与 IPC 架构、加固 Electron 安全配置、处理原生依赖、打包发布自动更新"时使用；漫剧创作工具场景与 ai-drama-expert 技能配合。
---

# Electron 桌面应用工程实践

为桌面应用提供从脚手架到发布的完整工程规程，安全基线不可妥协。详细的技术栈选型、目录结构、IPC 事件模型、任务队列、媒体处理、存储、打包与调试清单见 [references/electron-playbook.md](references/electron-playbook.md)。

## 使用场景

- 初始化或重构 Electron 项目(electron-vite + TypeScript + electron-builder)
- 设计主进程职责边界：任务调度、网络调用、文件读写、媒体处理只在主进程/utilityProcess
- 排查渲染层与主进程通信、任务状态同步、崩溃恢复问题
- 安全加固、密钥存储、打包签名、自动更新

## 步骤

1. 先读项目现有结构(AGENTS.md、package.json、electron-builder 配置)，确认版本与约定；无项目时按 reference 第 1 节脚手架初始化。
2. 按任务只读 reference 对应章节：架构看 §1–§3，安全看 §2，任务与媒体看 §4–§5，存储看 §6，发布看 §7，调试看 §8。
3. 任何新增 IPC 通道：在 `shared/types.ts` 定义通道名与 payload 类型，preload 逐白名单暴露，主进程校验入参。
4. 交付前跑通 dev 实测：启动、执行一个真实业务任务、产物落盘、重启后数据仍在，再报告结果。

## 注意事项

- 安全基线(§2)是硬约束：`contextIsolation: true`、`nodeIntegration: false`、`sandbox: true`、密钥只进主进程并用 safeStorage 加密、不加载远程 URL、不暴露通用 `ipcRenderer.send`。
- 长任务状态持久化在数据库，启动时向真实服务方核对状态而非直接标记失败——状态即事实。
- ffmpeg、原生模块(better-sqlite3)注意 rebuild 与 asarUnpack，Windows 路径转义先测。
- 本技能独立可用，不依赖具体业务；业务规则(如 AI 生成管线的成本与一致性策略)由业务侧技能提供。
