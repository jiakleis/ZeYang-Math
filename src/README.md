# 源码目录说明

本项目采用 Vinext/Next App Router 结构，实际页面路由位于根目录 `app/`，而不是传统 Vite 项目的 `src/pages/`。

- `src/components/`：核心客户端组件的统一导出入口。
- `src/data/`：模拟学习数据的统一导出入口。
- `src/types/`：TypeScript 类型的统一导出入口。
- `app/`：可运行的页面路由、布局、组件与全局样式源码。

保留此目录是为了让源码包同时具备常见的 `src/` 索引结构和 Vinext App Router 的实际运行结构。
