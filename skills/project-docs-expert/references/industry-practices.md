# 公开实践与出处

以下案例来自组织或项目自己的公开资料。采用哪一项，取决于项目的读者、发布方式和维护成本。

| 实践来源 | 公开做法 | 可借鉴的做法 |
| --- | --- | --- |
| Google 工程文档 | 指南主张以最少、准确的文档满足需要，并要求受影响文档随代码在同一变更中更新。设计文档在实现后可保留决策历史。[Google Documentation Best Practices](https://google.github.io/styleguide/docguide/best_practices.html) | 把文档差异纳入代码评审，同步清理失效说明。 |
| GitLab | GitLab 的文档规范要求审查 AI 产出的重复内容、无法验证的陈述和本可放进已有页面的内容。开发文档工作流细化了新功能在多个 MR 中逐步开放时的文档责任。[GitLab AI-generated content](https://docs.gitlab.com/development/documentation/styleguide/#ai-generated-content) · [GitLab Documentation Workflows](https://docs.gitlab.com/development/documentation/workflow/) | 先指定唯一维护入口。用户可接触功能时随对应变更更新文档，分批交付时写清可用范围。 |
| Canonical | 产品文档在 Git 中维护，通过 Sphinx 和 Read the Docs 构建发布。Canonical 引入 Diátaxis，按读者的学习、操作、查阅和理解需求组织材料。[Working in documentation at Canonical](https://canonical.com/documentation/working-in-documentation) · [Canonical 的 Diátaxis 实践](https://canonical.com/blog/diataxis-a-new-foundation-for-canonical-documentation) | 文档站按读者任务导航。仓库目录按已有维护边界组织也可以由站点映射。 |
| Vue | 为 Vue 核心的重大改变设置 RFC 流程，区分待讨论、进入实施流程、在稳定版交付和拒绝等状态。[Vue RFC 流程](https://github.com/vuejs/rfcs#the-rfc-life-cycle) | 用真实评审和发布记录推进提案状态，普通改动沿用 Issue 或 PR。 |
| Kubernetes | KEP 用于提出和协调增强项。进入发布时可要求生产就绪评审、测试计划与毕业标准。[Kubernetes KEP](https://github.com/kubernetes/enhancements/blob/master/keps/README.md) · [Enhancing Kubernetes one KEP at a Time](https://v1-33.docs.kubernetes.io/blog/2022/08/11/enhancing-kubernetes-one-kep-at-a-time/) | 跨团队或分阶段交付的提案连接验收、发布与风险证据，流程随变更规模调整。 |
| Michael Nygard | ADR 用短记录保存有长期影响的取舍。决定变更时标记旧记录并链接替代项。[Documenting Architecture Decisions](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions) | 用 ADR 或现有决策索引保存后续改动所需的背景。 |
| Ant Design 与 Keep a Changelog | Ant Design 的中文更新日志按版本和日期呈现具体变化并引用对应 PR。Keep a Changelog 建议维护给人阅读的版本级变更列表。[Ant Design 中文更新日志](https://github.com/ant-design/ant-design/blob/master/CHANGELOG.zh-CN.md) · [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) | 发布说明收录影响使用、升级或兼容性的变化。日常执行进度从 PR 或里程碑追溯。 |
| DORA | 文档质量研究关注清晰、易找和可靠等属性。[DORA Documentation quality](https://dora.dev/capabilities/documentation-quality/) | 整理前后用同几个读者问题做抽查，确认能否找到入口、识别适用版本和验证关键说法。 |

涉及版本化文档站时，[Docusaurus Versioning](https://docusaurus.io/docs/versioning) 展示了如何管理版本快照，也说明这种方式会增加维护成本。需要推荐或比较新平台时查当前官方资料。
