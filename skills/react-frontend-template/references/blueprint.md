# Frontend Blueprint

## Project Structure

```text
apps/web/
  package.json
  index.html
  vite.config.ts
  tsconfig.json
  tsconfig.app.json
  tsconfig.node.json
  components.json                    # shadcn Base UI preset、aliases
  orval.config.ts
  openapi.json                       # 后端导出或标注的 provisional fixture
  .env.example
  src/
    main.tsx
    vite-env.d.ts
    app/
      providers.tsx                  # 稳定的 QueryClientProvider 等
      router.tsx                     # router 与 typed context
      query-client.ts                # QueryClient factory/defaults
      app-shell.tsx                  # navigation、content、responsive shell
    routes/
      __root.tsx                     # root layout、error/not-found boundary
      index.tsx
      projects/
        index.tsx
        $projectId.tsx
    routeTree.gen.ts                  # TanStack 自动生成
    api/
      generated/                     # Orval 自动生成
      transport.ts                   # base URL、AbortSignal、safe errors
      api-error.ts                   # 统一前端错误结构
    features/projects/
      project-list.page.tsx
      project-detail.page.tsx
      project-form.tsx
      project-form.schema.ts
      project.queries.ts             # 仅业务 query composition/invalidation
    components/ui/                   # 实际用到的 shadcn/Base UI 组件
    lib/
      cn.ts
    styles/
      globals.css                    # Tailwind、tokens、global styles
pnpm-workspace.yaml
pnpm-lock.yaml
package.json
eslint.config.mjs
.gitignore
README.md
AGENTS.md
```

真实 shared UI state 出现时再创建 `stores/<purpose>.store.ts`；development mock 需要时放 `src/mocks/` 并隔离入口。单应用将 UI 保留在本地；多个应用实际共享时再提取 `packages/ui`。合并已有 workspace 与配置，不覆盖用户文件。

## Routing and Server State

- 使用 TanStack Router file-based routing；Vite 的 router plugin 放在 React plugin 前面，route generation 必须在 typecheck 前完成。TS 与 Vite aliases 保持一致。
- 在 route scope 使用 Zod validation 或官方兼容 adapter 校验 search params；filter、sort、pagination 放入 URL，navigation 使用 typed Link/params/search。
- 每个应用 instance 使用稳定的 QueryClient，同时注入 router context 和 QueryClientProvider。loader 用同一 query options 执行 `ensureQueryData` 或 prefetch，页面复用同一 cache。
- query key 必须包含影响结果的 resource、filter、pagination，以及适用的 tenant/space。复用 Orval 生成的 key/options，业务 wrapper 仅增加实际策略。
- 设置符合业务的 staleTime、retry、pending/error boundary；mutation 成功后精确 invalidation 或更新 cache。取消请求透传 AbortSignal，禁止无条件重试写操作。
- 页面支持直接访问、刷新和 not-found；README 说明生产 SPA history fallback。route guard 仅改善 UX，权限由后端执行。

## API Generation

- Orval 以 OpenAPI 为输入，生成 TanStack Query client 与 types。配置明确 HTTP client、输出路径、operationId 和 mutator；不依赖版本间变化的隐式默认值。
- 统一 transport 处理 base URL、身份凭据、cancellation、非成功 response 与安全错误。正确处理 204、JSON 和所需的非 JSON 类型；按实际 Orval 输出形状接入，不用类型断言掩盖 envelope 不一致。
- `api:generate` 使用可复现的 contract 输入；`api:check` 重生成并检查 tracked diff 与新增未跟踪文件，发现 contract/client drift。人工代码不得写入 generated 目录。
- Zod form schema 负责 UI 输入和转换；提交时通过 typed mapping 对接 generated API input。服务端仍负责 authoritative validation。
- API error 保留安全 code、message、requestId 与 field details；映射到表单或页面，不向用户直接展示 stack/SQL。凭据策略沿用已有 auth；Zustand 不持久化 token。
- `VITE_*` 都是公开配置，仅包含如 API base URL 的非敏感值。mock 通过 development-only 条件加载，production build 不默认启动 mock。

## Components and Forms

- 使用 shadcn/ui 的 Base UI variant/preset，按真实使用添加组件。核对 Base UI 的 composition API，不照搬其他 primitive 的 `asChild` 等假定。
- React Hook Form 与 `zodResolver` 连接。原生兼容 input 使用 register，受控 Select/Dialog 等按需要用 Controller；Zod transform/coercion 存在时区分 schema input/output 类型。
- 提供稳定 defaultValues；编辑数据就绪后有意 reset，避免 background refetch 覆盖 dirty draft。保存时保留输入，映射 server field error，提交成功后同步 Query cache。
- 字段具备 label、description、关联 error 和 focus 行为；提交提供 pending、防重复操作与成功反馈。删除说明对象和影响，按恢复能力使用确认或 undo。
- Zustand 使用小 store 与 selector，仅持久化有价值的 UI preference；普通 dialog、输入与临时 selection 优先就近 React state。

## Visual System

- Tailwind 使用与所选版本对应的 Vite 集成；建立 background、foreground、muted、border、primary、destructive 等 semantic tokens，统一 typography、spacing、radius 与 focus ring。
- 使用完整可静态发现的 class；有限视觉 variants 使用 CVA，业务模式用 composition。icon 统一尺寸与 stroke，icon-only button 提供 accessible name。
- 页面形成标题/说明、主要动作、筛选与内容层级；根据内容密度设计，不用重复 Card 或装饰占据主要空间。
- 窄屏重排 navigation、actions 和内容；表格明确横向滚动或简化列。覆盖长文本、空数据、loading、error/retry 与 pending mutation。
- 保持 keyboard navigation、可见 focus、contrast 和 reduced-motion。按需增加 dark mode，避免主题切换引入不一致 token。

## Runnable Delivery

- scripts 包含 `dev`、`build`、`preview`、`lint`、`typecheck`、`format:check`、`api:generate`、`api:check`；build/typecheck 前完成必要的 route/client generation。所有 script 对应实际文件和依赖。
- README 说明 Node/pnpm 要求、环境变量、API/contract 来源、启动与生产路由部署；AGENTS.md 写明真实目录、stack 与 state ownership。
- 完成主要功能后统一校验；可用浏览器中检查 list -> detail -> edit/save、URL 恢复、表单错误和窄屏。明确记录真实 API 集成与 development mock 的验证范围。
