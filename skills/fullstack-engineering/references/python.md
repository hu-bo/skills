# Python

## Project Structure

- 遵循仓库已有 package layout 和 tooling，不同时引入多个 formatter、linter 或 dependency manager。
- module 按 domain capability 组织；避免巨型 `utils.py`、循环 import 和跨 package 修改私有成员。
- public boundary 使用 type hint；对稳定数据结构优先使用 dataclass、TypedDict、Protocol 或项目已有 validation model。
- 不为静态类型满意而制造无业务含义的 wrapper；类型应让 contract 更清晰。

## Control Flow and Resources

- 使用 context manager 管理 file、connection、lock 和 transaction。
- exception 在能增加语义或完成恢复的边界捕获；避免 `except Exception` 后静默继续。
- 保留 exception chaining，向外部边界转换为稳定错误，同时避免泄露内部细节。
- async 与 sync 路径保持一致；不要在 event loop 中执行阻塞 I/O，必要时使用明确的 executor 边界。
- 并发工作设置 limit、timeout、cancellation 和结果收集策略。

## Data and Side Effects

- 将 parsing、validation、domain decision 与 I/O 分离，使核心逻辑可直接测试。
- mutable default、global singleton 和 import-time side effect 会隐藏状态，应避免。
- 数据转换尽量显式，拒绝依赖列顺序、隐式 timezone、locale 或浮点精度假设。
- script/CLI 返回明确 exit code，错误写入合适输出流，并避免部分写入留下不一致结果。

## Maintainability

- 函数围绕一个可命名责任组织；长函数优先按决策阶段拆分，而不是机械按行数拆分。
- comprehension 在保持直观时使用；多层 branching 或副作用改用普通循环。
- Protocol 适合已有多个实现或真实测试替身的边界，不为每个 class 创建 interface。
