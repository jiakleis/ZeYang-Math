# Phase 5.2 Step 6D-1 用户状态加载问题诊断报告

**项目**: 泽洋初中数学学习系统  
**版本**: v1.0.0-release  
**诊断日期**: 2026-07-20  
**问题**: 页面左下角和右上角显示"加载中..."

---

## 一、API 接口验证

### 测试环境
| 项目 | 值 |
|------|-----|
| 端口 | 51810 / 52597 |
| 后端 | FastAPI |
| 前端 | Next.js SSG (预渲染) |

### 1.1 `GET /api/v1/students/current`

| 项目 | 值 |
|------|-----|
| 请求URL | `http://127.0.0.1:51810/api/v1/students/current` |
| HTTP状态码 | **200** |
| 响应内容 | ✅ 正常 |
| 数据摘要 | `nickname: "泽洋同学"`, `grade: "初一"`, `streakDays: 0` |

```json
{
    "success": true,
    "data": {
        "nickname": "泽洋同学",
        "grade": "初一",
        "learningTarget": "巩固小学基础",
        "dailyQuestionGoal": 10,
        "avatar": null,
        "id": "student-current",
        "streakDays": 0
    }
}
```

### 1.2 `GET /api/v1/learning-data/overview`

| 项目 | 值 |
|------|-----|
| 请求URL | `http://127.0.0.1:51810/api/v1/learning-data/overview` |
| HTTP状态码 | **200** |
| 响应内容 | ✅ 正常 |
| 数据摘要 | `totalAnswers: 1`, `accuracy: 0.0`, `knowledgePointCount: 28` |

```json
{
    "success": true,
    "data": {
        "totalAnswers": 1,
        "accuracy": 0.0,
        "learningSeconds": 0,
        "masteredCount": 0,
        "knowledgePointCount": 28,
        "todayAnswers": 1,
        "weeklyAnswers": 1,
        "errorCount": 1,
        "recentPractices": [{"id": "bd162d0f...", "accuracy": 0.0}]
    }
}
```

### 1.3 `GET /api/v1/ai/config`

| 项目 | 值 |
|------|-----|
| 请求URL | `http://127.0.0.1:51810/api/v1/ai/config` |
| HTTP状态码 | **200** |
| applicationMode | **`"student"`** |
| aiEnabled | `false` |
| provider | `"fake"` |

### 结论
**后端API全部正常，数据完整。** 不存在请求失败或超时。

---

## 二、"加载中..." 显示原因分析

### 2.1 代码定位

#### 左下角 Sidebar（用户信息区）
**文件**: [components/layout/Sidebar.tsx](file:///e:/泽洋初中数学学习系统 - 副本/components/layout/Sidebar.tsx#L5)

```tsx
<div><b>{student?.nickname??"加载中..."}</b><small>{student?`${student.grade} · 连续 ${student.streakDays} 天`:""}</small></div>
```

当 `student` 为 `null` 时，显示 `"加载中..."`。

#### 右上角 AppHeader（用户信息区）
**文件**: [components/layout/AppHeader.tsx](file:///e:/泽洋初中数学学习系统 - 副本/components/layout/AppHeader.tsx#L4)

```tsx
<div><b>{student?.nickname??"加载中..."}</b><small>{student?.grade??""}</small></div>
```

当 `student` 为 `null` 时，显示 `"加载中..."`。

### 2.2 状态管理

**文件**: [app/LearningApp.tsx](file:///e:/泽洋初中数学学习系统 - 副本/app/LearningApp.tsx#L19)

```tsx
const [student, setStudent] = useState<ApiStudent|null>(null);

useEffect(()=>{
  studentApi.current().then(setStudent).catch(e=>notify(e instanceof Error?e.message:"学生数据加载失败"));
  aiAdminService.getConfig().then(config=>setShowAIAdmin(config.applicationMode==="self_use")).catch(()=>setShowAIAdmin(false));
}, []);
```

**状态流转**:
```
初始状态: student = null
  ↓
useEffect 执行
  ↓
studentApi.current() → GET /api/v1/students/current
  ↓
┌─ 成功 → setStudent(data) → UI 更新为 nickname
└─ 失败 → notify(error) → student 保持 null → UI 永久显示 "加载中..."
```

### 2.3 预渲染HTML

**文件**: [dist/server/prerendered-routes/index.html](file:///e:/泽洋初中数学学习系统 - 副本/dist/server/prerendered-routes/index.html)

预渲染的静态HTML中已经硬编码了 `"加载中..."`：

```html
<!-- 左下角 -->
<div class="student"><div class="avatar">泽</div><div><b>加载中...</b><small></small></div></div>

<!-- 右上角 -->
<div class="header-user"><div class="avatar">泽</div><div><b>加载中...</b><small></small></div></div>

<!-- 首页内容 -->
<h2>你好，同学 👋</h2>
<p>正在加载你的学习情况...</p>
```

这些是 Next.js 的 **SSG 静态预渲染** 结果。React hydration 应在客户端 JavaScript 执行后将其替换为实际数据。

---

## 三、API 客户端分析

### 3.1 baseUrl 计算

**文件**: [services/apiClient.ts](file:///e:/泽洋初中数学学习系统 - 副本/services/apiClient.ts#L35-L42)

```typescript
function configuredBaseUrl() {
  if (typeof window !== "undefined") {
    const { hostname, port } = window.location;
    const isDesktopOrigin = hostname === "127.0.0.1" && !["3000", "3001"].includes(port);
    if (isDesktopOrigin) return "";
  }
  return process.env.NEXT_PUBLIC_API_BASE_URL ?? "";
}
```

在桌面环境 (pywebview) 中：
- `window.location.hostname` = `"127.0.0.1"`
- `window.location.port` = `"51810"` (或其他后端端口)
- `isDesktopOrigin` = `true` (端口不是 3000/3001)
- `baseUrl` = `""`

**API调用使用相对路径**，如 `/api/v1/students/current`，解析到 `http://127.0.0.1:51810/api/v1/students/current`。✅ 无问题。

### 3.2 模块初始化

```typescript
export const apiClient = createApiClient();  // 行80 - 模块级单例
```

`createApiClient()` 在模块首次加载时调用，`configuredBaseUrl()` 在此时执行。

- **SSR期间** (构建时): `window` 不可用 → `baseUrl` 取自 `process.env.NEXT_PUBLIC_API_BASE_URL` → `""`
- **客户端水合** (浏览器): `window` 可用 → `baseUrl` 取自 `window.location` → `""`

两种情况下 `baseUrl` 都是 `""`，API 调用使用相对路径。✅ 无问题。

---

## 四、前端路由对比

| 前端调用 | 后端路由 | 匹配 |
|----------|----------|------|
| `/api/v1/students/current` | `GET /students/current` | ✅ |
| `/api/v1/learning-data/overview` | `GET /learning-data/overview` | ✅ |
| `/api/v1/error-book` | `GET /error-book` | ✅ |
| `/api/v1/mastery` | `GET /mastery` | ✅ |
| `/api/v1/ai/config` | `GET /ai/config` | ✅ |

**前后端路由完全匹配。** ✅

---

## 五、applicationMode 实际值

| 来源 | 值 |
|------|-----|
| `GET /api/v1/ai/config` → `applicationMode` | **`"student"`** |
| 含义 | 学生模式（普通用户模式） |

---

## 六、根因诊断

### 后端 API：全部正常

`students/current`、`learning-data/overview`、`ai/config` 均返回 200，数据完整。

### 预渲染 HTML：显示"加载中..."是预期行为

Next.js SSG 预渲染的静态 HTML 中 `student` 状态为 `null`，这是正常的初始状态。React hydration 应在客户端 JavaScript 执行后更新为实际数据。

### 持久显示"加载中..."的可能原因

#### 原因1: JavaScript 加载失败（最可能）

pywebview 的 WebView2 引擎可能无法加载 React 应用的 JavaScript bundle。

**证据**:
- 预渲染 HTML 是静态的，`"加载中..."` 是 baked-in 文本
- 如果 JavaScript 不执行，`useEffect` 永远不会运行
- `studentApi.current()` 永远不会被调用
- `student` 状态永远是 `null` → 永远显示 `"加载中..."`

**验证方法**:
1. 在 pywebview 窗口中按 F12 打开开发者工具
2. 检查 Console 选项卡是否有 JavaScript 错误
3. 检查 Network 选项卡是否加载了 `/assets/` 下的 JS 文件

#### 原因2: API 调用失败但未显示错误

如果 JavaScript 加载成功，但 `studentApi.current()` 失败，`catch` 处理只会调用 `notify()`（Toast 提示），不会更新 `student` 状态。

**验证方法**:
1. 检查页面是否有 Toast 提示"学生数据加载失败"
2. 检查浏览器 Console 是否有网络错误

#### 原因3: React Strict Mode 导致双重调用

React 18 在开发模式下会双重调用 `useEffect`。在预渲染的 SSG 页面中，React 可能以 strict mode 运行，导致 `useEffect` 执行两次。但这不会导致永久加载状态。

#### 原因4: WebView2 缓存问题

`pywebview` 使用 `private_mode=True` (incognito)，这可能导致某些 WebView2 行为异常。

**文件**: [desktop/webview.py](file:///e:/泽洋初中数学学习系统 - 副本/desktop/webview.py#L104)

```python
webview.start(gui="edgechromium", debug=False, private_mode=True)
```

---

## 七、诊断结论

| 检查项 | 状态 | 说明 |
|--------|------|------|
| `students/current` API | ✅ 200 | 数据完整 |
| `learning-data/overview` API | ✅ 200 | 数据完整 |
| `ai/config` API | ✅ 200 | applicationMode: "student" |
| 前端路由匹配 | ✅ | 所有路由一致 |
| `apiClient` baseUrl | ✅ | 相对路径，无问题 |
| 预渲染HTML | ⚠️ | 包含"加载中..."静态文本 |
| JavaScript 执行 | ❓ | 无法在无头环境验证 |
| API 调用是否由前端发起 | ❓ | 无法在无头环境验证 |

### 最可能原因

**前端 JavaScript 在 WebView2 中未正确加载或执行**，导致 `useEffect` 中的 `studentApi.current()` 未被调用，`student` 状态保持 `null`，UI 始终显示预渲染的 `"加载中..."`。

### 需要用户验证

1. **在桌面环境中启动 EXE**，打开开发者工具（如果有），检查：
   - Console 是否有 JavaScript 错误
   - Network 选项卡是否成功加载 JS/CSS 资源
   - 是否有 `GET /api/v1/students/current` 请求发出

2. **检查 `/assets/` 路径下的 JS 文件是否可访问**：
   - 在浏览器中打开 `http://127.0.0.1:PORT/assets/LearningApp-ElKcougV.js`
   - 确认 JavaScript 文件内容正确返回

3. **检查 pywebview 的 `private_mode` 是否影响 JS 执行**

---

*报告生成时间: 2026-07-20 CST*