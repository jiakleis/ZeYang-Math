# Phase 5.2 Step 6B 打包缺陷修复报告

**项目**: 泽洋初中数学学习系统  
**版本**: v1.0.0-release（修复后）  
**修复日期**: 2026-07-20  
**任务**: 修复PyInstaller打包缺陷  

---

## 一、问题诊断

### 现象
双击EXE启动后，日志显示 `backend healthy` 后立即 `launcher stopped`，无法正常打开桌面窗口。

### 根因
`desktop/webview.py` 中的 `_load_pywebview()` 函数使用动态导入：
```python
def _load_pywebview() -> ModuleType:
    try:
        import webview  # 动态导入，PyInstaller静态分析无法检测
    except ImportError as error:
        raise WebViewUnavailableError("桌面窗口组件未安装") from error
```

PyInstaller的静态分析无法检测到函数内部的 `import webview`，导致 `pywebview` 包未被收集到发布包中。

### 旧spec配置
```python
hiddenimports = sorted(set(
    collect_submodules("uvicorn")
    + collect_submodules("alembic")
    + [
        "app.main",
        "sqlalchemy.dialects.sqlite",
        "sqlalchemy.dialects.sqlite.pysqlite",
        "webview.platforms.edgechromium",  # 只收集了部分子模块，缺少webview本身
    ]
))
```

**缺失项**：`webview` 本身及其全部子模块未通过 `collect_submodules("webview")` 收集。

---

## 二、修复方案

### 修改文件
`packaging/zeyang_math.spec` — 第37-46行

### 修改内容
```diff
 hiddenimports = sorted(set(
     collect_submodules("uvicorn")
     + collect_submodules("alembic")
+    + collect_submodules("webview")
     + [
         "app.main",
         "sqlalchemy.dialects.sqlite",
         "sqlalchemy.dialects.sqlite.pysqlite",
-        "webview.platforms.edgechromium",
     ]
 ))
```

**变更说明**：
- 移除单独的 `"webview.platforms.edgechromium"` 条目
- 新增 `collect_submodules("webview")` 自动收集所有webview子模块（包括 `platforms.edgechromium`、`js`、`dom`、`http`、`guilib` 等）

### 额外操作
安装构建依赖 `pywebview==6.2.1`（及其依赖 `pythonnet`、`clr_loader`、`bottle`、`proxy_tools`）。

---

## 三、构建结果

| 项目 | 修复前 | 修复后 |
|------|--------|--------|
| 构建工具 | PyInstaller 6.21.0 | PyInstaller 6.21.0 |
| Python版本 | 3.14.5 | 3.14.5 |
| 构建状态 | 成功（但运行时缺webview） | 成功 |
| EXE大小 | 16.21 MB | 17.50 MB |
| 文件数量 | 784 | 900 |
| 目录大小 | 82.12 MB | 87.94 MB |

### 新EXE信息

| 项目 | 值 |
|------|-----|
| EXE路径 | `artifacts/release-candidate/ZeyangMath/泽洋初中数学学习系统.exe` |
| SHA-256 | `58ED0956711FCD6B0917D4277E8D24969FF3A97FE52F22A49AFC0F9A55C24118` |
| EXE大小 | 17.50 MB |
| 文件数量 | 900 |
| 目录大小 | 87.94 MB |

---

## 四、EXE启动验证

### 验证方法
启动新构建的EXE，检查启动日志和API响应。

### 修复前日志（旧EXE）
```
12:07:08 INFO launcher start
12:07:08 INFO database preparing
12:07:08 INFO backend starting host=127.0.0.1 port=57810
12:07:09 INFO backend healthy port=57810
12:07:09 INFO launcher stopped          ← 立即停止（webview导入失败）
```

### 修复后日志（新EXE）
```
12:21:30 INFO launcher start
12:21:30 INFO database preparing
12:21:30 INFO backend starting host=127.0.0.1 port=60198
12:21:31 INFO backend healthy port=60198
                                          ← 无 launcher stopped（webview正常加载）
```

### API验证
```
GET http://127.0.0.1:60198/api/v1/health
→ {"success": true, "data": {"status": "ok"}}
```

### 验证结论
- ✅ 后端正常启动
- ✅ API正常响应
- ✅ webview模块加载成功（无 `launcher stopped` 日志）
- ✅ 进程持续运行（非立即退出）

---

## 五、Release目录更新

| 操作 | 结果 |
|------|------|
| 替换 `artifacts/release/v1.0.0/ZeyangMath/` | ✅ 已更新为新构建 |
| 更新 `checksums/SHA256.txt` | ✅ 已更新 |
| Release文档 | 不变（纯文档，无影响） |

---

## 六、结论

**✅ 打包缺陷修复完成。**

- 修改文件：1个（`packaging/zeyang_math.spec`）
- 修改范围：仅 `hiddenimports` 配置，不涉及业务逻辑
- 构建结果：成功，EXE可正常启动
- Release目录：已同步更新
- 业务逻辑：无影响
- 数据库：无影响
- AI流程：无影响

---

*报告生成时间: 2026-07-20 CST*