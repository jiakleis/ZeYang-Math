# 泽洋初中数学学习系统后端

Phase 2.1 使用 FastAPI、SQLAlchemy 2.x、Alembic 和 SQLite 建立本地业务后端。本阶段不包含 DeepSeek、AI功能、推荐算法或前端改动。

## 本地开发

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -e ".[test]"
.venv/Scripts/python -m alembic upgrade head
.venv/Scripts/python -m uvicorn app.main:app --reload
```

默认数据库位于仓库根目录 `database/local/zeyang_math.db`，可用 `ZEYANG_DATABASE_URL` 覆盖。

## 导入知识点

```bash
.venv/Scripts/python -m app.database.seed
```

导入以稳定 `code` 为幂等键，可安全重复执行；已有知识点会同步更新，不会重复插入。

当前导入28个知识点和31道本地题目，题型覆盖 `choice`、`fill`、`calculation`、`solution`。

## Phase 2.3 API

```text
GET   /api/v1/students/current
PATCH /api/v1/students/current
POST  /api/v1/practices
GET   /api/v1/practices/{id}
PUT   /api/v1/practices/{id}/answers/{questionId}
POST  /api/v1/practices/{id}/submit
GET   /api/v1/practices/{id}/result
```

选择题和填空题使用本地规则批改。计算题和解答题仅保存答案并返回待批改状态，本阶段不接入AI，也不生成虚假评分。

## 测试

```bash
.venv/Scripts/python -m pytest
```
