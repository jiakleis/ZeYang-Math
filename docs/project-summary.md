# 泽洋初中数学学习系统 v1.0 项目总结

## 项目背景

初中数学学习不仅需要题目，还需要把练习、反馈、复习和再次训练连接起来。本项目的目标是建立一个学生能够独立理解和使用的本地学习系统，同时验证 AI 生成内容如何在严格安全边界下进入教育业务。

项目没有把 AI 直接放进学生答题主链路，而是将 AI 定位为题目生产工具：AI 先生成候选题，系统验证、人工审核并正式发布后，学生才可以使用。这一选择既保留 AI 的生产效率，也降低错误内容污染正式题库的风险。

## 技术路线

前端使用 React、TypeScript 和 Vinext，保留既有高保真组件和页面布局，通过统一 API Client 接入真实 FastAPI 数据。后端使用 FastAPI，按 Route、Service、Repository 分层；SQLite 保存本地数据，Alembic 管理迁移。

学生业务以 Question、PracticeSession、AnswerRecord、ErrorBook 和 MasteryRecord 为核心，形成可离线运行的学习闭环。AI 业务以 AIProvider、PromptRegistry、结构化 Schema、GenerationService、Validation Service、AICandidateQuestion、审核和 Publish Service 组成独立生产链路。

## 最大难点

### AI 结构化输出

真实模型输出存在格式不稳定风险。项目采用固定版本 Prompt、完整 JSON 契约、`extra="forbid"` 的严格 Schema 和脱敏校验摘要，不自动补字段、不静默转换、不保存完整原始响应，从源头避免不确定数据进入业务层。

### Provider 隔离

GenerationService 只依赖 AIProvider 协议，通过 Factory 选择 FakeProvider 或 DeepSeekProvider。真实网络由显式门控控制，默认测试不联网、不使用真实 Key、不产生费用；重试、Token 和 Attempt 日志保持供应商无关。

### Candidate 审核

AI Candidate 与正式 Question 之间设置独立持久化和状态机。机器验证状态与人工审核状态分离，发布前重新验证、计算规范化内容哈希并查重，只有 Publish Service 可以创建正式 Question。

### 学习闭环

系统将题目生产与学生学习连接起来，同时维护正确业务语义：选择题内部统一保存选项 Key；未作答不是错误，不进入错题本，也不影响掌握度；首页、错题和学习数据统一来自真实数据库。

## 最终成果

v1.0 已具备以下完整能力：

```text
AI 生成
  +
自动验证
  +
人工审核
  +
正式发布
  +
学生练习与学习反馈
```

产品侧完成学习首页、智能练习、答题、练习报告、错题本、学习数据和掌握度反馈。AI 侧完成 FakeProvider 与 DeepSeekProvider、安全配置、网络门控、结构化输出、验证、候选题持久化、审核、发布、幂等和日志追踪。

## 质量与验收

- 后端自动化测试：223+ 项
- 前端测试、TypeScript 检查与 Vinext 构建已纳入回归流程
- 完成 FakeProvider 全 Mock 验证和单题真实 DeepSeek 小规模验证
- 完成 AI 生成到正式 Question，再到学生练习反馈的真实业务闭环验收
- 完成多轮真人学生体验验收和核心问题复测

测试覆盖配置安全、Provider、Prompt、Schema、验证、生成、重试、Token 日志、Candidate 生命周期、发布、学生接口、练习、评分、错题和掌握度等关键边界。

## 项目价值

本项目形成了第一个可复用的“AI 辅助软件开发案例库”：不仅交付了可运行产品，也沉淀了从需求、设计、开发、测试、真人验收到冻结交付的阶段化流程，以及 AI 内容进入正式业务系统所需的隔离、验证、审核和安全发布方法。

当前版本为 v1.0.0 冻结版本。新增能力应进入后续版本规划，不直接扩大冻结基线范围。
