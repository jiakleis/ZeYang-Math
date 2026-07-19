# 泽洋初中数学学习系统

面向初中学生的个人数学学习系统，提供模拟智能练习、答题、结果分析、薄弱专题、错题复习与学习数据展示。

## 当前阶段

Phase 1.5：前端工程重构与正式开发基础建设。当前不接入 DeepSeek API，不建立正式数据库。

## 已完成功能

- 首页学习概览、今日任务与学习记录
- 按年级联动筛选专题，配置并生成模拟练习
- 四类题型渲染、真实前端倒计时、答题卡与提交确认
- 模拟结果、薄弱知识点、错题筛选及学习趋势
- 设置在 `sessionStorage` 中保留；API Key 默认为空
- 清空模拟数据的严格确认文字校验
- 统一 Modal/Toast，未使用浏览器原生 `alert`

## 技术栈

TypeScript、React 19、Next.js 16 API、Vinext/Vite、ESLint、Node.js Test Runner。

## 目录

- `app/`：路由入口与全局样式
- `components/`：layout、common 及各业务页面组件
- `types/`：按领域拆分的正式类型
- `data/mock/`：按业务拆分的模拟数据
- `services/`：AI、练习、批改、错题、掌握度与设置服务接口
- `utils/`：掌握度、答题状态与确认规则
- `tests/`：领域单元测试及构建产物基础渲染测试

## 安装与运行

```bash
pnpm install
pnpm dev
```

浏览器访问终端输出的本地地址。

## 构建、Lint 与测试

```bash
npm run build
npm run lint
npm test
```

也可使用 `pnpm build`、`pnpm lint`、`pnpm test`。

## 仍为模拟功能的内容

题目生成、主观题批改、变式题、连接测试、学习记录、掌握度、错题及清空数据均为本地模拟；服务层不会发送网络请求。设置仅在当前浏览器会话保存。

## 安全说明

仓库不包含真实 API Key。API Key 输入框默认空白，本阶段不应输入生产密钥；即使填写也只存于当前会话，MockAIService 不会访问 DeepSeek。

## 模板代码处理

已移除 ChatGPT 登录辅助、空 `src/components`/`src/data`/`src/types` 入口和过期模板测试。`worker/`、`vite.config.ts` 与 Cloudflare 构建插件暂时保留，因为 Vinext 的本地构建和渲染测试依赖其 Worker 产物；D1/Drizzle 示例将在确认迁移出 Vinext 构建链后再安全删除。

## 后续阶段

建议下一阶段先确定本地数据模型与迁移策略，再实现安全的服务端 DeepSeek 代理、结构化输出校验、内容哈希去重、失败重试与可观测性。不要在浏览器端持久化或直接发送真实密钥。
