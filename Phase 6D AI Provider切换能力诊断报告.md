# Phase 6D AI Provider 切换能力诊断报告

**项目**: 泽洋初中数学学习系统 v1.0.0-release
**诊断时间**: 2026-07-20
**目标**: 确认管理员是否可以从 fake 切换到 DeepSeek
**原则**: 禁止修改代码

---

## 一、AI 配置接口诊断

### 1.1 GET /api/v1/ai/config

**路由**: [ai_config.py:84-92](file:///e:/泽洋初中数学学习系统 - 副本/backend/app/api/v1/routes/ai_config.py#L84-L92)

**返回 Schema** (`AIConfigResponse`): [config_api.py:8-16](file:///e:/泽洋初中数学学习系统 - 副本/backend/app/ai/schemas/config_api.py#L8-L16)

| 字段 | 类型 | 说明 |
|------|------|------|
| `application_mode` | `str` | `"student"` 或 `"self_use"` |
| `ai_enabled` | `bool` | AI 功能开关 |
| `provider` | `str` | 当前 provider（`"fake"` / `"deepseek"`） |
| `model` | `str` | 当前模型名 |
| `network_enabled` | `bool` | 网络开关 |
| `has_credential` | `bool` | 是否已配置 API Key |
| `ready` | `bool` | 是否就绪（综合判断） |

**结论**: 所有 4 个目标字段（`provider`, `model`, `aiEnabled`, `networkEnabled`）全部返回，字段完整。

---

## 二、前端 AI 管理页面诊断

### 2.1 页面结构

| 文件 | 角色 |
|------|------|
| [components/ai-admin/AIAdminPage.tsx](file:///e:/泽洋初中数学学习系统 - 副本/components/ai-admin/AIAdminPage.tsx) | AI 管理主页面 |
| [services/aiAdminService.ts](file:///e:/泽洋初中数学学习系统 - 副本/services/aiAdminService.ts) | AI 管理 API 服务层 |
| [types/ai-admin.ts](file:///e:/泽洋初中数学学习系统 - 副本/types/ai-admin.ts) | AI 管理类型定义 |
| [app/ai-admin/page.tsx](file:///e:/泽洋初中数学学习系统 - 副本/app/ai-admin/page.tsx) | `/ai-admin` 路由入口 |

### 2.2 Provider 和 Model 控件检查

**当前 UI 状态**（[AIAdminPage.tsx:84](file:///e:/泽洋初中数学学习系统 - 副本/components/ai-admin/AIAdminPage.tsx#L84)）：

```tsx
<span>Provider<b>{config.provider}</b></span>
<span>模型<b>{config.model}</b></span>
```

| 控件 | 存在？ | 类型 | 说明 |
|------|:------:|------|------|
| Provider 显示 | ✅ | 只读 `<b>` 标签 | 显示当前 provider 值 |
| Provider 选择控件 | ❌ | — | **不存在**下拉/单选控件 |
| Model 显示 | ✅ | 只读 `<b>` 标签 | 显示当前 model 值 |
| Model 选择控件 | ❌ | — | **不存在**下拉/输入控件 |

**存在的控件**:
- AI 功能开关（toggle switch）：[AIAdminPage.tsx:86-89](file:///e:/泽洋初中数学学习系统 - 副本/components/ai-admin/AIAdminPage.tsx#L86-L89)
- 网络访问开关（toggle switch）：[AIAdminPage.tsx:90-93](file:///e:/泽洋初中数学学习系统 - 副本/components/ai-admin/AIAdminPage.tsx#L90-L93)
- DeepSeek Key 输入框 + 保存/删除/测试按钮：[AIAdminPage.tsx:94-97](file:///e:/泽洋初中数学学习系统 - 副本/components/ai-admin/AIAdminPage.tsx#L94-L97)

### 2.3 服务层支持

[aiAdminService.ts:14](file:///e:/泽洋初中数学学习系统 - 副本/services/aiAdminService.ts#L14)：

```typescript
updateConfig: (data: Partial<Pick<AIConfigStatus, "aiEnabled" | "provider" | "model" | "networkEnabled">>) => 
  client.put<AIConfigStatus>("/api/v1/ai/config", data)
```

**结论**: 前端服务层 `updateConfig()` **支持**传入 `provider` 和 `model` 字段，但 UI 页面**未暴露**对应的选择控件。管理员无法通过 UI 切换 provider 或 model。

---

## 三、后端 PUT /api/v1/ai/config 诊断

### 3.1 请求 Schema

**UpdateAIConfigRequest** ([config_api.py:18-34](file:///e:/泽洋初中数学学习系统 - 副本/backend/app/ai/schemas/config_api.py#L18-L34))：

```python
class UpdateAIConfigRequest(SchemaBase):
    ai_enabled: bool | None = None
    provider: Literal["fake", "deepseek"] | None = None    # ← 支持 "deepseek"
    model: str | None = Field(default=None, min_length=1, max_length=100)
    network_enabled: bool | None = None
```

| 字段 | 是否支持 | 约束 |
|------|:--------:|------|
| `provider="deepseek"` | ✅ | `Literal["fake", "deepseek"]`，仅接受这两个值 |
| `model="deepseek-chat"` | ✅ | `str`，1-100 字符，无其他约束 |
| `ai_enabled` | ✅ | `bool` |
| `network_enabled` | ✅ | `bool` |

### 3.2 更新处理流程

**路由**: [ai_config.py:95-105](file:///e:/泽洋初中数学学习系统 - 副本/backend/app/api/v1/routes/ai_config.py#L95-L105)

```
PUT /api/v1/ai/config { provider: "deepseek", model: "deepseek-chat" }
    │
    ▼
update_ai_config(payload: UpdateAIConfigRequest)
    │
    ▼
AIConfigurationAPIService.update(request)
    │  [configuration_api_service.py:62-77]
    │  1. _require_self_use() → 检查是否为 self_use 模式
    │  2. 合并新配置到 current config
    │  3. _configuration.update(config) → 保存到 AppConfigStore
    │
    ▼
返回更新后的 AIConfigResponse
```

**结论**: 后端完全支持 `provider="deepseek"` 和 `model="deepseek-chat"`。Pydantic 验证确保 provider 只能是 `"fake"` 或 `"deepseek"`，model 为 1-100 字符的字符串。

---

## 四、DeepSeek Provider 完整链路诊断

### 4.1 Key 读取

**存储层**: [credentials.py](file:///e:/泽洋初中数学学习系统 - 副本/backend/app/ai/credentials.py)

| 组件 | 实现 |
|------|------|
| 凭据目标名 | `"ZeyangMath/DeepSeekApiKey"` (line 12) |
| 存储方式 | Windows Credential Manager (`CredWriteW` / `CredReadW`) |
| 编码方式 | UTF-16 LE |
| 持久化级别 | `CRED_PERSIST_LOCAL_MACHINE` |
| 用户名标识 | `"ZeyangMath"` |

**Key 读取流程**（[configuration_api_service.py:126-131](file:///e:/泽洋初中数学学习系统 - 副本/backend/app/ai/configuration_api_service.py#L126-L131)）：

```
AIConfigurationAPIService.create_provider()
    │
    ├── try: stored_key = self._credentials.get_key()
    │   └── WindowsCredentialStore.get_key()
    │       └── _WindowsCredentialBackend.read("ZeyangMath/DeepSeekApiKey")
    │           └── CredReadW() → 返回 UTF-16 LE 解码的字符串
    │
    ├── except CredentialStoreUnavailableError: stored_key = None
    │
    └── key = stored_key or self._base_settings.deepseek_api_key
        └── 优先使用凭据管理器中的 Key，回退到环境变量
```

**结论**: Key 读取链路完整，支持 Windows Credential Manager 和环境变量双重来源。

### 4.2 HTTP 调用

**传输层**: [http_client.py](file:///e:/泽洋初中数学学习系统 - 副本/backend/app/ai/providers/http_client.py)

| 组件 | 实现 |
|------|------|
| HTTP 库 | `httpx.AsyncClient` |
| 协议 | HTTPS only（强制验证，line 60） |
| 认证方式 | `Authorization: Bearer {api_key}` (line 47) |
| Content-Type | `application/json` (line 48) |
| 超时设置 | connect + read + write + pool（line 32-37） |
| 证书验证 | `verify=True` (line 40) |
| 错误处理 | `httpx.TimeoutException` → `TimeoutError`, `httpx.HTTPError` → `RuntimeError` |

**请求模型** ([deepseek_models.py](file:///e:/泽洋初中数学学习系统 - 副本/backend/app/ai/providers/deepseek_models.py))：

```python
DeepSeekChatCompletionRequest(
    url: str,              # endpoint URL
    api_key: str,          # API Key（repr 中隐藏）
    payload: dict,         # 请求体（repr 中隐藏）
    connect_timeout: float, # 连接超时
    read_timeout: float,   # 读取超时
)
```

**结论**: HTTP 调用链路完整，强制 HTTPS，Bearer 认证，超时和错误处理完善。

### 4.3 返回解析

**DeepSeekProvider.generate_structured()** ([deepseek.py:59-83](file:///e:/泽洋初中数学学习系统 - 副本/backend/app/ai/providers/deepseek.py#L59-L83))：

```
1. 构建请求体（system prompt + user prompt + json_object format）
2. http_client.post_chat_completion() → 发送 HTTP 请求
3. 检查 HTTP 状态码（401/403/429/5xx/4xx）
4. 解析 JSON 响应
5. 提取 choices[0].message.content
6. 二次 JSON 解析（content 是 JSON 字符串）
7. 提取 token 用量（prompt_tokens, completion_tokens）
8. 返回 ProviderResponse
```

**错误处理** ([deepseek.py:103-112](file:///e:/泽洋初中数学学习系统 - 副本/backend/app/ai/providers/deepseek.py#L103-L112))：

| 状态码 | 错误类型 | 说明 |
|:------:|----------|------|
| 401/403 | `AIConfigurationError` | 凭据被拒绝 |
| 429 | `AIProviderRateLimitError` | 速率限制 |
| 5xx | `AIProviderError` | 服务端错误 |
| 4xx (其他) | `AIProviderError` (retryable=False) | 请求被拒绝 |

**结论**: 返回解析链路完整，双层 JSON 解析，状态码错误处理覆盖全面。

---

## 五、完整切换流程验证

### 5.1 从 fake 切换到 DeepSeek 的完整路径

```
步骤 1: 管理员启动 (--admin)
    ↓
步骤 2: 前端调用 GET /api/v1/ai/config
    ↓ 返回: { provider: "fake", model: "fake-question-model", ... }
    ↓
步骤 3: 用户输入 Key → 保存到 Windows Credential Manager
    ↓ PUT /api/v1/ai/credentials/deepseek
    ↓
步骤 4: 用户切换 provider 和 model（通过 API，UI 暂不支持）
    ↓ PUT /api/v1/ai/config { provider: "deepseek", model: "deepseek-chat" }
    ↓
步骤 5: 用户开启 AI 开关
    ↓ PUT /api/v1/ai/config { aiEnabled: true }
    ↓
步骤 6: 用户开启网络开关
    ↓ PUT /api/v1/ai/config { networkEnabled: true }
    ↓
步骤 7: 用户测试连接
    ↓ POST /api/v1/ai/config/test
    ↓ → AIConfigurationAPIService.create_provider()
    ↓   → DeepSeekProvider.generate_structured()
    ↓   → HTTP POST to DeepSeek API
    ↓   → 返回 provider, model, latency
    ↓
步骤 8: 系统就绪，候选题生成使用 DeepSeekProvider
    ↓ POST /api/v1/ai/generation/candidates
    ↓ → get_generation_ai_provider()
    ↓   → AIConfigurationAPIService.create_provider()
    ↓     → effective.provider == "deepseek" → DeepSeekProvider
```

### 5.2 切换条件矩阵

| 条件 | 检查位置 | 是否必须 |
|------|----------|:--------:|
| `application_mode == "self_use"` | `config_api_service.py:120` | ✅ 必须 |
| `ai_enabled == True` | `config_api_service.py:122` | ✅ 必须 |
| `network_enabled == True` | `config_api_service.py:124` | ✅ 必须 |
| `provider == "deepseek"` | `config_api_service.py:113` | ✅ 必须 |
| 有效 API Key（凭据管理器或环境变量） | `config_api_service.py:127-132` | ✅ 必须 |
| `real_ai_test` 自动设置 | `config_api_service.py:137` | ✅ 自动 |
| `DeepSeekHttpClient` 自动创建 | `config_api_service.py:139-141` | ✅ 自动 |

---

## 六、诊断结论

### 6.1 总体评估

| 诊断维度 | 状态 | 说明 |
|----------|:----:|------|
| GET /api/v1/ai/config 返回字段 | ✅ 完整 | 7 个字段全部返回，包含 provider/model/aiEnabled/networkEnabled |
| Provider 选择控件（前端） | ⚠️ 缺失 | UI 只显示 provider/model，无选择控件 |
| Model 选择控件（前端） | ⚠️ 缺失 | UI 只显示 provider/model，无选择控件 |
| PUT /api/v1/ai/config 支持 provider="deepseek" | ✅ 支持 | Pydantic 限制 `Literal["fake", "deepseek"]` |
| PUT /api/v1/ai/config 支持 model="deepseek-chat" | ✅ 支持 | `str`，1-100 字符 |
| Key 读取链路 | ✅ 完整 | Windows Credential Manager + 环境变量回退 |
| HTTP 调用链路 | ✅ 完整 | httpx + HTTPS + Bearer 认证 |
| 返回解析链路 | ✅ 完整 | 双层 JSON 解析 + 状态码错误处理 |

### 6.2 关键发现

**发现 1: 前端缺少 Provider/Model 选择控件**

当前 AI 管理页面只以只读方式展示 provider 和 model（`<b>{config.provider}</b>` / `<b>{config.model}</b>`），没有提供下拉选择或输入控件。管理员无法通过 UI 切换 provider 或 model。

- 前端服务层 `aiAdminService.updateConfig()` **支持**传入 `provider` 和 `model` 参数
- 后端 `UpdateAIConfigRequest` **支持** `provider: "fake" | "deepseek"` 和 `model: str`
- 但 UI 组件 `AIAdminPage.tsx` **未实现**对应的选择控件

> 管理员可以通过直接调用 API 完成切换，但无法通过 UI 操作。

**发现 2: 后端完整支持切换到 DeepSeek**

后端从 API 接口 → 配置服务 → 凭证管理 → Provider 工厂 → HTTP 调用 → 响应解析，全链路支持 DeepSeek Provider。只需满足 6 个条件，系统即可从 `FakeProvider` 切换到 `DeepSeekProvider`。

**发现 3: 安全设计完善**

- Provider 默认 `"fake"`，不会意外调用外部 API
- 切换需要管理员手动完成 4 步操作（输入 Key → 选 provider → 开 AI → 开网络）
- `real_ai_test` 门控在工厂层提供额外保护
- Key 存储在 Windows Credential Manager，不保存明文

### 6.3 切换能力判断

| 问题 | 答案 |
|------|------|
| 管理员是否可以从 fake 切换到 DeepSeek？ | **是**，后端全链路支持 |
| 通过 UI 可以切换吗？ | **否**，前端缺少 provider/model 选择控件 |
| 通过 API 可以切换吗？ | **是**，`PUT /api/v1/ai/config { provider: "deepseek" }` 即可 |
| 切换到 DeepSeek 后能正常工作吗？ | **是**，Key 读取、HTTP 调用、返回解析链路完整 |

---

## 七、附录：相关文件清单

| 文件 | 核心类/函数 | 角色 |
|------|-----------|------|
| `app/api/v1/routes/ai_config.py` | `get_ai_config()`, `update_ai_config()` | 配置 API 路由 |
| `app/ai/schemas/config_api.py` | `UpdateAIConfigRequest`, `AIConfigResponse` | 请求/响应 Schema |
| `app/ai/configuration_api_service.py` | `AIConfigurationAPIService` | API 层配置 + 凭据协调 |
| `app/ai/configuration.py` | `AIConfigurationService`, `EffectiveAISettings` | 配置管理 |
| `app/ai/providers/factory.py` | `get_ai_provider()` | Provider 工厂 |
| `app/ai/providers/deepseek.py` | `DeepSeekProvider` | DeepSeek API 适配器 |
| `app/ai/providers/fake.py` | `FakeProvider` | 模拟 Provider |
| `app/ai/providers/http_client.py` | `DeepSeekHttpClient` | HTTP 传输层 |
| `app/ai/providers/deepseek_models.py` | `DeepSeekChatCompletionRequest` | HTTP 请求模型 |
| `app/ai/credentials.py` | `WindowsCredentialStore` | 凭据管理器 |
| `components/ai-admin/AIAdminPage.tsx` | `AIAdminPage` | 前端 AI 管理页面 |
| `services/aiAdminService.ts` | `aiAdminService` | 前端 AI 管理服务层 |
| `types/ai-admin.ts` | `AIConfigStatus` | 前端类型定义 |
| `app/LearningApp.tsx` | `LearningApp` | 前端应用入口（showAIAdmin 控制） |

---

*报告生成时间: 2026-07-20*
*诊断原则: 只读分析，不修改代码*