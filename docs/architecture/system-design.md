# 系统架构设计

## 设计目标

系统采用前后端分层架构，将页面展示、业务规则、数据访问和 AI 供应商能力隔离。AI 不是学生学习流程的运行时强依赖：即使 AI 网络关闭，已经发布的正式题目仍可完成完整学习闭环。

## 系统结构

```text
Frontend（React + TypeScript + Vinext）
                    |
                    v
             FastAPI API
                    |
                    v
              Service Layer
                    |
                    v
             Repository Layer
                    |
                    v
          SQLite + Alembic
```

### Frontend

负责学生页面、交互状态和 API 调用，不保存 AI Key，不包含 Provider 判断，也不直接访问数据库。

### FastAPI API

负责 HTTP 参数接收、请求 Schema 校验、Service 调用和统一响应转换。Route 不承载 Prompt、Provider、验证或发布业务规则。

### Service Layer

负责学生、练习、评分、错题、掌握度、候选题生命周期和发布事务等业务规则，是状态变化的主要控制边界。

### Repository Layer

负责持久化查询和写入。Repository 不越过业务边界，例如 Candidate Repository 不直接创建 Question。

### SQLite 与 Alembic

SQLite 保存学生学习数据、正式题库、AI 批次、脱敏日志和候选题。Alembic 管理数据库结构版本，业务版本冻结后不得绕过迁移修改表结构。

## AI 结构

```text
                GenerationService
                       |
                       v
                  AIProvider
                  /        \
                 v          v
          FakeProvider  DeepSeekProvider
                       |
                       v
                   Candidate
                       |
                       v
                   Validation
                       |
                       v
                     Review
                       |
                       v
                    Publish
                       |
                       v
                    Question
```

### Provider 隔离

GenerationService 依赖统一 AIProvider 协议，不判断供应商类型。Provider Factory 根据后端配置装配 FakeProvider 或 DeepSeekProvider；未知 Provider、DeepSeek 缺少 Key 或网络门控关闭时明确失败，不自动降级。

### 结构化输出边界

PromptRegistry 提供固定版本 Prompt，ProviderResponse 经过严格 Pydantic Schema 解析。系统不自动补字段、不重命名字段、不删除未知字段，也不将原始 AI 输出直接写入正式题库。

### Candidate 安全边界

AI 输出先成为 CandidateQuestion，经自动验证后持久化为 AICandidateQuestion。机器验证状态与人工审核状态分别管理，防止“验证通过”等同于“允许发布”。

### 发布边界

候选题只有同时满足验证有效、质量门槛和人工批准条件时才可发布。Publish Service 重新验证和查重，系统生成正式题目的 ID、来源、校验状态、内容哈希及审计关联。

## 学习业务结构

正式 Question 进入 PracticeSession；学生答案保存为 AnswerRecord。提交后只对已回答题目评分，错误答案进入 ErrorBook，并由有效答题更新 MasteryRecord。未作答保留为独立状态，不计错、不进入错题本、不影响掌握度。

## 安全原则

- API Key 只允许由后端环境变量读取。
- 默认使用 FakeProvider，AI 网络默认关闭。
- 日志不保存 Authorization、API Key、完整 Prompt、完整原始响应或学生敏感信息。
- Candidate 不能控制正式 Question 的系统字段。
- AI 生成、审核、发布与学生练习保持分层隔离。
