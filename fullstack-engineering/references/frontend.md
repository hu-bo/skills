# Frontend

以现代、清晰、有完成度的产品界面为目标：通过 typography、留白、色彩层级与细腻交互组织内容。下面是可按品牌和页面用途调整的设计建议。

## Visual Direction

风格提取自 Nova agent-web-ui 的 styles.css、app-shell、home、landing，以及 Button/Card/Dialog 源码；以源码中的视觉处理为依据。

- **Workspace**：浅 Slate 底色、白色内容面板、深色文字，Indigo 用于品牌、选中导航、链接和 focus。整体轻盈、安静，兼顾工作台的信息密度。
- **Landing**：深 Slate 背景、白色大标题、Indigo 局部强调，搭配低透明度细网格、柔和光晕与产品展示区，形成现代技术产品气质。
- **Hierarchy**：页头包含简短引导、明确标题、辅助说明和主要动作；内容按任务重要性排列，列表、分区和必要的 Card 配合使用。
- **Surface**：细边框、轻 ring、柔和 shadow 区分层次；Dialog 使用更明显的 elevation，backdrop 轻微模糊。半透明材质适合浮动导航和 overlay。
- **Color balance**：项目基础 Button 使用中性深色 primary，导航与品牌使用 Indigo；提取时分别保留 action 与 brand accent 的角色，按产品需要统一成 semantic tokens。

## Design Tokens

以下数值取自项目实现，可作为初始设计参考：

| Role | Starting point |
|---|---|
| Canvas / surface | `#f8fafc` / `#ffffff` |
| Heading / body / secondary | Slate 950–900 / Slate 700–600 / Slate 500 |
| Border / divider | Slate 200 / Slate 100 |
| Brand / selected | Indigo 600 / Indigo 50–100 |
| Status | Emerald、Amber、Rose 的浅底 + 深色文字 + 状态点 |
| Radius | 控件约 8–10px，Card 12–14px，Dialog 16px，Badge pill |
| Soft shadow | `0 12px 40px -20px rgb(15 23 42 / 0.2)` |
| Typography | Geist Variable + system/CJK fallback，正文 14–16px |
| Spacing | 页面 20/24/32px，区域 24–32px，组件内部 12–20px |

页面标题通常 24–30px、semibold、tight tracking；落地页可放大到 36–60px。辅助信息以字号、字重和颜色形成次级层次。token 在 theme 中集中表达，dark mode 根据实际 surface 调整；参考项目仍有硬编码浅色样式，不能仅凭 dark token 判断页面已支持暗色。

## Layout and Components

- 桌面工作台采用约 256px sidebar + 主内容区，内容居中并设合理 max-width；大屏可用主次双栏，中小屏自然堆叠。
- sidebar 使用紧凑分组、图标与选中浅底；移动端转换为 drawer，保留清楚的关闭入口与足够触控面积。
- Card 使用白底、圆角和细边界，列表内部以轻 divider 分行；hover 轻微改变背景、图标颜色或箭头位置。
- Button 提供 primary、outline、ghost、destructive 等清楚层级；桌面可紧凑，移动端适当增大。Lucide icon 常用 16–20px，icon-only 操作配可读名称。
- Dialog 采用标题/说明、内容、操作区的清晰布局；侧滑面板适合创建、配置和详情。Base UI 承担 focus、keyboard 和 overlay 行为。
- 动效以短促淡入、轻微位移和状态转换为主，支持 reduced-motion。hover 才出现的辅助操作也应能通过 keyboard 与 touch 发现。

## Frontend Stack

提炼自 [react-frontend-template](../../react-frontend-template/SKILL.md)，按项目已有选型和实际需求使用：

- **React + Vite + TypeScript**：应用、构建与类型基础；**TanStack Router**：导航、params、URL search 与 route composition。
- **shadcn/ui + Base UI + Tailwind CSS**：可维护的组件源码、交互基础与 token-driven 样式；`cn()` 组合 clsx/tailwind-merge，有限 variant 可用 CVA。
- **TanStack Query + Orval**：从后端 OpenAPI 生成 client/types/query options，用于读取、缓存、mutation 和 invalidation；统一 transport 处理 base URL、凭据与错误。
- **React Hook Form + Zod**：输入、draft、validation 与字段错误；**Zustand**：真正跨组件的 UI state，简单交互就近使用 React state。

## Implementation Notes

业务代码按 feature 聚合，route 保持简短；基础组件、API generated output 与业务组件分开。小型项目可以合并文件，有复用需要时再提取公共模块。

```text
src/
  app/                 # providers、router、shell
  routes/              # route composition
  features/<feature>/  # page、form、业务 query
  components/ui/       # shadcn/Base UI
  api/                 # generated client、transport
  styles/              # theme、global styles
```

URL 管理可分享的筛选，Query 管理服务端数据，Form 管理未提交输入，local state/Zustand 管理 UI 状态。沿单次操作组合这些能力，减少同步代码。

API contract 由后端导出，Orval 重新生成 client；loader 与页面可复用 query options。表单在保存失败时保留输入并就近展示错误，成功后更新相关 cache。generated 文件通过源 contract 和配置维护。

## Interaction and Finish

为实际存在的 loading、empty、error/retry、saving 和 success 提供一致反馈；空态说明下一步，错误状态提供可执行的恢复入口。

交付前查看窄屏、长文本和真实内容密度，检查 keyboard、focus、label、contrast 与滚动行为。完成主要功能后统一进行适合本次改动的静态校验和浏览器检查，视觉结果与运行状态一并说明。
