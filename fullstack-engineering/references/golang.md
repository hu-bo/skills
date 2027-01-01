# Go

## Package Design

- package 按 capability 和 owner 组织，名称简短具体；避免 `common`、`util`、`base` 等无边界集合。
- consumer 在需要替换或测试的边界定义小 interface；不要提前为每个 struct 创建 interface。
- constructor 只接收必要依赖并建立有效对象，不隐藏 network、goroutine 或昂贵 I/O。
- 避免 import cycle 和跨 package 暴露内部数据结构；public API 只公开调用方真正需要的内容。

## Errors and Context

- error 增加操作和关键标识语义，并使用 `%w` 保留 cause；调用方通过 `errors.Is/As` 判断类别。
- 不按字符串匹配 error，也不在每层重复 log 同一个错误。
- `context.Context` 作为 request-scoped cancellation 和 deadline 载体，通常为第一个参数；不要存入 struct 或传递业务数据。
- HTTP/RPC 边界集中映射 domain error，避免 handler 内散落不同语义。

## Concurrency and Lifecycle

- 每个 goroutine 必须有明确 owner、停止条件和错误去向。
- channel 用于 ownership transfer 或 synchronization，不作为默认容器；明确关闭方，receiver 不关闭 channel。
- 使用 `errgroup`、semaphore 或 worker pool 实现 `bounded concurrency`，传播 cancellation。
- service shutdown 等待必要 goroutine，关闭 listener、connection 和 background worker，防止 leak。

## Maintainability

- 优先直接、线性的控制流和 early return；避免为模拟面向对象层次建立空壳 abstraction。
- table-driven test 用于共享行为矩阵，但不要把完全不同的场景塞进难读的巨大表格。
- 数据库 transaction 由 use case 或明确 owner 控制，repository 不应暗中开启彼此不一致的 transaction。
- 性能改动以 benchmark、profile 或生产证据为依据，先保证 correctness 和可读性。
