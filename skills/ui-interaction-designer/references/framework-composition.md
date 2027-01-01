# React、Vue 组件与交互组合指南

用于 UI 设计需要决定组件边界、组件库用法、共享状态或交互逻辑抽离的任务。先遵循仓库约定和所选库的版本；本指南补充跨框架的判断原则，不替代实际组件 API 文档。

## 先理解现有栈

- 查看实际页面、`package.json`、现有基础组件、token、状态管理方式及仓库指令。确认框架和组件库版本，组件是带样式的完整控件还是 headless/accessibility primitives。
- 若存在框架或组件库专用 skill，按需一起读取。实现前查官方组件 API，特别是受控状态、事件、ref、slot、focus 管理和状态属性。
- 以仓库已使用的组件库为主。不要在同一产品里无理由混用多个 Button、Dialog、Select 或 Toast 实现，也不要只为原型视觉临时新增依赖。
- 利用组件库已有的键盘操作、焦点管理、禁用/选中状态和语义结构；在这些行为之上定制颜色、排版和尺寸。headless 不表示已经自动有完整无障碍行为，逐项核对交互责任。
- 包装第三方控件时保留其要求的 DOM 元素、props、事件、ref 和状态属性，正确合并调用方行为与组件库行为。若无法保留这些契约，优先使用库提供的 composition、slot、render prop 或公开扩展方式。

## 何时抽离组件

组件边界以**职责和交互契约**决定，不以 JSX 行数或“看起来能复用”为唯一理由。

- 多处出现同一业务对象、视觉结构和状态行为时，提取有业务含义的组件，例如 `ModelStatus`、`UsageFilterBar`。它应有清楚的输入、回调和状态展示规则。
- 一个局部区域有独立职责、需要独立理解或反复调整时，即使暂时只用一次，也可以作为页面内的小组件；不要为了每个 `span`、图标或单个容器建组件。
- 页面负责组合任务流程；共享基础控件负责通用语义和交互；业务组件把业务数据显示和共享操作组合起来。避免跨多层只转发参数的壳组件，以及吞掉业务上下文的万能组件。
- 提取前说明复用点、状态 owner 和公开契约。若组件只是改名转发、变化点互不相关，或 API 需要大量布尔参数才能应付假想场景，就留在调用处或缩小职责。
- 用少量语义明确的 variant 表达真实设计差异，例如 `size`、`tone`、`density`；避免调用方用任意 class 组合出互相矛盾的状态。
- 可定制内容优先用 composition、React `children`/render props 或 Vue slots 承载。只在消费者确实需要改变内部结构时开放插槽，不为每个子元素都增加配置 API。

## 交互状态与组件 API

先定义交互，再选 API：组件接受哪些状态，用户可以触发什么动作，动作后谁更新状态，失败时怎么恢复。

- 为实际存在的状态建立契约：默认、hover、focus-visible、pressed、selected、disabled、loading 和 validation/error。组件库暴露 `data-*` 状态时优先按这些真实状态设置样式；不要从文案或 DOM 顺序猜测状态。
- 对需要父级协调、URL 同步或表单库管理的状态使用受控接口（当前值 + 变更回调）；仅组件内部使用的短暂状态可局部管理。支持 default/uncontrolled 模式时，明确初始化值与之后更新行为，避免父子各存一份互相不同步的状态。
- 主要动作由组件回调或框架事件表达，不让展示组件暗中拥有 API 请求或全局状态。忙碌、成功、失败等呈现应由其真实状态驱动。
- 交互组件使用正确语义元素，并保留键盘行为、焦点可见性和可访问名称。组合触发器和弹层时检查焦点进入、退出、关闭和返回行为。
- 不要把视觉效果写成与行为无关的状态：如果显示“展开”箭头、选中样式或 loading spinner，对应的 `expanded`、`selected`、请求状态应真实存在且一致。

## React 判断规则

- 每份状态只有一个 owner。一个控件的展开状态留在控件本身；多个组件必须同步时，把状态移到最近共同父级或项目指定的状态层，通过 props 传入并通过回调表达用户意图。
- 在父组件与自定义 Hook 之间选择时：组件负责呈现和局部交互；Hook 负责可复用的 stateful logic、外部订阅或生命周期同步。React Hook 共享逻辑，不会让不同调用自动共享同一份 state。
- 只有当逻辑确实可复用，或从组件提取后让状态/副作用边界更清楚时才建 Hook。不要为缩短文件创建只返回一个纯函数结果的 Hook、通用 `useMount`，或只包装一行 setter 的 Hook。
- 自定义 Hook 用具体职责命名，以 `use` 开头；只在 React 组件或自定义 Hook 顶层调用。订阅和 Effect 要有正确清理；先检查是否有框架/库提供的状态或事件 API，避免不必要的 Effect。

## Vue 判断规则

- props 是向下的数据流；子组件通过明确的 `emit` 事件请求父级更新，不直接修改 props 或嵌套对象来偷偷改写父级状态。输入型组件若要受控，采用项目常用的 `v-model` 契约。
- 视觉结构和交互布局由组件承载；可变内容通过 slots 表达。slot props 只暴露消费者确实需要的信息，避免用一个泛化渲染 slot 让组件内部行为变得不可预测。
- Composable 用于共享或整理 stateful logic、响应式数据和副作用生命周期；组件用于共享逻辑和视觉布局。Composable 返回明确的 refs/state 与 actions，不返回整段页面 UI。
- 每次调用 composable 默认有各自独立状态；跨组件共享的单例状态必须明确放在 store、模块级服务或项目规定的状态 owner 中。监听器、定时器等副作用要在组件生命周期结束时清理。

## 设计与实现的对应

原型可展示组件的真实状态，但不要因为原型能用 JS 模拟某状态，就推断产品架构必须使用特定 Hook、Composable 或组件库。用户确认原型后，再结合仓库现有栈选择最小且清楚的代码边界；实现应重用已经设计好的状态和反馈，不得丢失空态、错误、键盘或焦点行为。

## 官方资料

- React：[在组件间共享状态](https://react.dev/learn/sharing-state-between-components)、[用自定义 Hook 复用逻辑](https://react.dev/learn/reusing-logic-with-custom-hooks)、[Hook 调用规则](https://react.dev/reference/rules/rules-of-hooks)。
- Vue：[Composables](https://vuejs.org/guide/reusability/composables.html)、[组件 Props](https://vuejs.org/guide/components/props)、[组件事件](https://vuejs.org/guide/components/events)、[Slots](https://vuejs.org/guide/components/slots)。
- React Aria：[样式与交互状态](https://react-aria.adobe.com/styling)、[定制与组合](https://react-aria.adobe.com/customization)。
- Radix Primitives：[组件组合](https://www.radix-ui.com/primitives/docs/guides/composition)。
