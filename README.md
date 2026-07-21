# 泽洋初中数学学习系统

面向初中学生的个人数学学习系统，提供智能练习、答题、结果分析、薄弱专题、错题复习与学习数据展示。

## 功能特性

- **首页学习概览**：今日任务、学习记录、掌握度进度
- **智能练习生成**：按年级联动筛选专题，配置并生成练习
- **答题系统**：四类题型渲染、倒计时、答题卡与提交确认
- **结果分析**：模拟结果、薄弱知识点、学习趋势图表
- **错题复习**：错题筛选、分类复习、掌握度追踪
- **学习数据**：学习趋势、知识点掌握度统计
- **AI 管理**：AI Provider 配置（支持 DeepSeek）、题目生成、题库发布

## 软件截图

| 首页 | 练习 |
|:---:|:---:|
| ![首页](screenshots/01_首页.png) | ![练习](screenshots/02_练习.png) |

| 答题 | 错题 |
|:---:|:---:|
| ![答题](screenshots/03_答题.png) | ![错题](screenshots/04_错题.png) |

| AI 管理 |
|:---:|
| ![AI管理](screenshots/06_AI管理.png) |

## 技术栈

### 前端
- TypeScript、React 19、Next.js 16
- Vinext/Vite、ESLint、Node.js Test Runner
- Tailwind CSS 3

### 后端
- Python 3.14、FastAPI、SQLAlchemy 2.x
- Alembic（数据库迁移）、httpx
- PyInstaller（桌面打包）

## 目录结构

```
.
├── app/                 # Next.js 路由入口与全局样式
├── components/          # UI 组件（layout、common、业务页面）
├── types/              # TypeScript 类型定义
├── data/mock/          # 模拟数据
├── services/           # 前端服务层
├── backend/            # FastAPI 后端
│   ├── app/            # 应用代码
│   ├── tests/          # 后端测试
│   └── alembic/        # 数据库迁移
├── database/           # 数据库种子数据
├── desktop/            # 桌面应用入口
├── packaging/          # PyInstaller 打包配置
└── docs/               # 项目文档
```

## 安装与运行

### 前端开发

```bash
pnpm install
pnpm dev
```

### 后端开发

```bash
cd backend
pip install -e .
python -m uvicorn app.main:app --reload
```

### 桌面应用

```bash
cd backend
pip install -e .
python -m desktop.launcher
```

管理员模式：

```bash
python -m desktop.launcher --admin
```

## 构建与测试

```bash
# 前端构建
pnpm build

# 前端 Lint
pnpm lint

# 前端测试
pnpm test

# 后端测试
cd backend
pytest
```

## AI 配置

系统支持配置 AI Provider 用于题目生成：

1. 运行管理员模式：`python -m desktop.launcher --admin`
2. 访问 AI 管理页面
3. 选择 Provider（Fake / DeepSeek）
4. 输入 API Key 并保存（使用 Windows 凭据管理器安全存储）

## 安全说明

- 仓库不包含真实 API Key，默认为空
- API Key 使用 Windows 凭据管理器安全存储
- 敏感信息检测已集成到桌面启动器中
- 学生模式默认不启用 AI 和网络

## 许可证

MIT License