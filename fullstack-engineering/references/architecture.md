# Architecture

## Design Direction

- 从用户结果和 domain state transition 出发，再决定模块和接口。
- 将 decision、execution、persistence、presentation 分开，但不为分层而分层。
- 用稳定 contract 隔离真正会变化的边界，例如外部 provider、transport 或持久化实现。
- 一个模块应有清晰 owner。跨模块读取内部表、内部 store 或私有结构会形成隐式耦合。

## Abstraction Threshold

仅在以下条件同时基本成立时提取 abstraction：

- 重复或变化已经在真实代码中出现，而不是预测出来。
- 能准确命名共同概念、输入输出和不变量。
- 调用方不需要了解内部特例，抽象没有变成大量 boolean option。
- 单独测试抽象比测试各处分支更容易。

若 abstraction 只是 `pass-through`、只有一个实现、隐藏重要控制流或让定位代码更困难，保留直接实现或合并相邻层。

## Contracts and Data Flow

- API、event、schema 和 shared type 应有一个 canonical source；生成物不得被手工并行维护。
- 明确 nullable、optional、default、version 和 error semantics，避免靠调用方猜测。
- 写操作考虑 duplicate request、partial failure 和 retry；只有实际存在重试路径时才增加 idempotency 机制。
- 对跨层功能追踪一次完整链路，并在每个边界确认 owner、validation、cancellation、error mapping 和 observable state。

## Maintainability

- 优先小而完整的 feature module，不建立按技术名堆放且跨目录跳转的碎片结构。
- 避免 hidden global、ambient context 和远距离副作用；依赖通过构造、参数或框架标准机制显式传入。
- 配置在启动边界完成解析和验证，运行期使用 typed configuration。
- 复杂算法先用清晰的数据结构和阶段命名表达，再考虑压缩代码。
- 为不明显的不变量保留注释或测试；删除与实现脱节的注释。
