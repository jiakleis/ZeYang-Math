# Phase 6C AI Provider 诊断报告

**项目**: 泽洋初中数学学习系统 v1.0.0-release
**诊断时间**: 2026-07-20
**诊断范围**: AI Provider 选择链（仅诊断，不修复）
**原则**: 禁止修改代码

---

## 一、当前管理员模式 AI 配置

### 默认配置（Settings 类）

| 配置项 | 默认值 | 来源 |
|--------|--------|------|
| `application_mode` | `"student"` | `config.py:18` |
| `ai_enabled` | `False` | `config.py:19` |
| `ai_provider` | `"fake"` | `config.py:20` |
| `ai_model` | `"fake-question-model"` | `config.py:21` |
| `ai_network_enabled` | `False` | `config.py:28` |
| `deepseek_api_key` | `""` (空字符串) | `config.py:26` |
| `real_ai_test` | `False` | `config.py:29` |

### 管理员模式启动后的配置

当以 `--admin` 参数启动时，`APPLICATION_MODE` 环境变量设为 `"self_use"`，但 **AI 开关仍然全部默认关闭**：

| 配置项 | 值 |
|--------|-----|
| `application_mode` | `"self_use"` |
| `ai_enabled` | `False` |
| `ai_provider` | `"fake"` |
| `ai_model` | `"fake-question-model"` |
| `ai_network_enabled` | `False` |

> 即使管理员模式启动，AI 和网络仍然是关闭的，"fake" 是默认 provider。

---

## 二、AI 生成服务完整调用链

### 2.1 调用链全景图

```
HTTP POST /api/v1/ai/generation/candidates
    │
    ▼
[ai_generation.py:107] generate_candidates()
    │ 创建 GenerateQuestionsCommand
    │
    ▼
[ai_generation.py:75-85] get_ai_question_generation_service()
    │
    ├── get_db() → Session
    ├── get_generation_ai_provider() → AIProvider  ← 关键注入点
    └── AICandidateService(session) → CandidateResultStore
    │
    ▼
[generation_service.py:90] AIQuestionGenerationService.generate_questions()
    │
    ├── PromptRegistry.get() → 渲染 system/user prompt
    ├── ProviderRequest (operation="generateQuestions")
    ├── retry_policy.execute(provider.generate_structured)
    ├── QuestionGenerationOutput.model_validate() → Pydantic 校验
    ├── CandidateValidationService.validate() → 逐题验证
    └── AICandidateService.create_candidates() → 持久化到 DB
```

### 2.2 Provider 注入点（关键路径）

```
[ai_generation.py:62-72] get_generation_ai_provider()
    │
    ├── http_client = get_deepseek_http_client()
    │   └── 返回 None (line 57-59: "No production transport is installed")
    │
    └── configuration.create_provider(fake_mode="validQuestions", http_client=None)
        │
        ▼
    [configuration_api_service.py:106-146] AIConfigurationAPIService.create_provider()
```

### 2.3 各层职责

| 层级 | 类/文件 | 职责 |
|------|---------|------|
| **路由层** | `ai_generation.py` | 接收 HTTP 请求，组装依赖 |
| **配置层** | `AIConfigurationAPIService` | 读取配置 + 凭据，决定 provider 类型 |
| **配置层** | `AIConfigurationService` | 存储和读取应用配置（不含密钥） |
| **工厂层** | `factory.py:get_ai_provider()` | 根据 Settings 创建具体 Provider 实例 |
| **服务层** | `AIQuestionGenerationService` | 编排 prompt → 生成 → 校验 → 持久化 |
| **Provider 层** | `FakeProvider` / `DeepSeekProvider` | 执行实际生成（模拟/真实 API） |

---

## 三、DeepSeek Provider 存在性确认

### 3.1 文件位置

| 文件 | 类 | 状态 |
|------|-----|:----:|
| [providers/deepseek.py](file:///e:/泽洋初中数学学习系统 - 副本/backend/app/ai/providers/deepseek.py) | `DeepSeekProvider` | ✅ 存在 |
| [providers/deepseek_models.py](file:///e:/泽洋初中数学学习系统 - 副本/backend/app/ai/providers/deepseek_models.py) | `DeepSeekHttpTransport`, `DeepSeekChatCompletionRequest` | ✅ 存在 |
| [providers/http_client.py](file:///e:/泽洋初中数学学习系统 - 副本/backend/app/ai/providers/http_client.py) | `DeepSeekHttpClient` | ✅ 存在 |

### 3.2 DeepSeekProvider 特性

- `name = "deepseek"`
- 构造函数需要 `api_key`, `http_client`, `model`, `max_tokens`, `timeout_seconds`, `endpoint`
- `generate_structured()` 方法通过 `http_client.post_chat_completion()` 调用 DeepSeek API
- 支持 `response_format: {"type": "json_object"}` 结构化输出
- 包含完整的 HTTP 状态码错误处理（401/403/429/5xx/4xx）

---

## 四、Fake Provider 何时被选择

### 4.1 决策树

```
get_ai_provider(settings, fake_mode, http_client)
    │
    ├── settings.ai_provider == "fake" ?
    │   ├── YES → FakeProvider(model, mode)  ← 当前默认路径
    │   └── NO  → 继续判断
    │
    └── settings.ai_provider == "deepseek" ?
        ├── deepseek_api_key 为空？
        │   └── YES → 抛出 AIConfigurationError
        ├── http_client is None ?
        │   ├── ai_network_enabled == False？
        │   │   └── YES → 抛出 AINetworkDisabledError
        │   ├── real_ai_test == False？
        │   │   └── YES → 抛出 AINetworkDisabledError  ← 关键门控
        │   └── 都通过 → 创建 DeepSeekHttpClient → 继续
        └── 返回 DeepSeekProvider(...)
```

### 4.2 Fake Provider 被选中的三个场景

| 场景 | 触发条件 | 涉及文件 |
|------|----------|----------|
| **场景 1: 默认启动** | `ai_provider = "fake"`（默认值），无需任何额外配置 | `config.py:20` |
| **场景 2: 管理员模式但 AI 未开启** | `AIConfigurationAPIService.create_provider()` 中 `effective.provider == "fake"` → 直接返回 `FakeProvider` | `configuration_api_service.py:113-118` |
| **场景 3: 管理员手动配置 provider 为 fake** | 通过 API 设置 `provider: "fake"` 后，`effective.provider == "fake"` | `configuration_api_service.py:113` |

### 4.3 切换到 DeepSeek 需要的条件（全部满足）

| 条件 | 检查位置 | 当前状态 |
|------|----------|:--------:|
| 1. `application_mode == "self_use"` | `config_api_service.py:120` | `--admin` 启动后 ✅ |
| 2. `ai_enabled == True` | `config_api_service.py:122` | ❌ 默认 False |
| 3. `network_enabled == True` | `config_api_service.py:124` | ❌ 默认 False |
| 4. `provider == "deepseek"` | `config_api_service.py:113` | ❌ 默认 "fake" |
| 5. 有效的 DeepSeek API Key | `config_api_service.py:127-132` | ❌ 默认空 |
| 6. `real_ai_test == True` | `config_api_service.py:137` | ✅ API Service 自动设置 |
| 7. 有效的 `http_client` (非 None) | `config_api_service.py:139-141` | ✅ API Service 自动创建 |

### 4.4 关键发现：两层门控

**门控 1 — 配置层** (`AIConfigurationAPIService.create_provider()`, 第 113 行):
```python
if effective.provider == "fake":
    return get_ai_provider(effective.apply_to(self._base_settings), ...)
```
→ 只要 `effective.provider == "fake"`，**直接返回 FakeProvider，不检查任何其他条件**。

**门控 2 — 工厂层** (`factory.py:get_ai_provider()`, 第 27-28 行):
```python
if not settings.real_ai_test:
    raise AINetworkDisabledError("Real AI execution is disabled")
```
→ 当 `http_client=None` 时，`real_ai_test` 必须为 `True`。这是防止直接调用 `get_ai_provider()` 误用真实 AI 的安全门控。

> `AIConfigurationAPIService.create_provider()` 正确地在切换到 DeepSeek 时设置 `real_ai_test=True` 并创建 `DeepSeekHttpClient`，避开了门控 2。

---

## 五、Provider 选择流程图

```
POST /api/v1/ai/generation/candidates
    │
    ▼
get_generation_ai_provider()
    │
    http_client = None  ← get_deepseek_http_client() 始终返回 None
    │
    ▼
AIConfigurationAPIService.create_provider(fake_mode="validQuestions", http_client=None)
    │
    ├── effective.provider == "fake" ?
    │   │
    │   ├── YES → get_ai_provider(settings, fake_mode="validQuestions", http_client=None)
    │   │         │
    │   │         └── settings.ai_provider == "fake"
    │   │               └── return FakeProvider(model="fake-question-model", mode="validQuestions")
    │   │                   ✅ 生成 Fake 题目（如 "Fake题目1：计算 1 + 1 的值。"）
    │   │
    │   └── NO (provider == "deepseek")
    │         │
    │         ├── _require_self_use() → mode == "self_use" ? ✅
    │         ├── effective.ai_enabled ? ✅
    │         ├── effective.network_enabled ? ✅
    │         ├── 获取 credential (Windows Credential Manager / env)
    │         ├── 设置 real_ai_test = True
    │         ├── 创建 DeepSeekHttpClient(network_enabled=True)
    │         │
    │         └── get_ai_provider(settings, http_client=DeepSeekHttpClient)
    │               │
    │               └── settings.ai_provider == "deepseek" && http_client is not None
    │                     └── return DeepSeekProvider(api_key, http_client, model, ...)
    │                         ✅ 调用真实 DeepSeek API
    │
    └── 其他 provider → 抛出 AIConfigurationError("Unsupported AI provider")
```

---

## 六、诊断结论

### 6.1 现状总结

| 维度 | 状态 |
|------|------|
| DeepSeek Provider 实现 | ✅ 完整实现（`deepseek.py`），支持 HTTP 调用、结构化输出、错误处理 |
| Fake Provider 实现 | ✅ 完整实现（`fake.py`），支持 14 种模拟模式 |
| Provider 工厂 | ✅ 正确实现（`factory.py`），根据 `settings.ai_provider` 选择 |
| 配置服务 | ✅ 正确实现（`configuration_api_service.py`），含完整门控 |
| 两层门控 | ✅ 设计合理：配置层 + 工厂层双重保护 |
| 默认 provider | `"fake"` — 安全默认值 |
| 当前行为 | 管理员模式启动后，若无手动配置，所有生成请求使用 FakeProvider |

### 6.2 不修改代码的结论

**当前系统设计正确，无缺陷。**

- Fake Provider 作为默认值，确保 AI 不会意外调用外部服务
- 切换到 DeepSeek 需要管理员手动完成 4 步操作（输入 Key → 开启 AI → 开启网络 → 选择 provider）
- 工厂层 `real_ai_test` 门控提供额外安全保护，防止绕过配置服务直接调用 `get_ai_provider()` 误用真实 AI
- `get_deepseek_http_client()` 返回 `None` 是设计意图（注释："No production transport is installed during the full-Mock phase"），不影响 `AIConfigurationAPIService` 内部自动创建 `DeepSeekHttpClient`

### 6.3 Provider 切换条件速查

| 当前状态 | 输入 Key | 开启 AI | 开启网络 | 选 provider | 结果 |
|:--------:|:--------:|:-------:|:--------:|:-----------:|------|
| ❌ | ❌ | ❌ | ❌ | ❌ | FakeProvider |
| ✅ | ❌ | ❌ | ❌ | ❌ | FakeProvider |
| ✅ | ✅ | ❌ | ❌ | ❌ | FakeProvider |
| ✅ | ✅ | ✅ | ❌ | ❌ | FakeProvider |
| ✅ | ✅ | ✅ | ✅ | ❌ (fake) | FakeProvider |
| ✅ | ✅ | ✅ | ✅ | ✅ (deepseek) | DeepSeekProvider |

---

## 七、附录：相关文件清单

| 文件 | 核心类/函数 | 角色 |
|------|-----------|------|
| `app/ai/providers/deepseek.py` | `DeepSeekProvider` | DeepSeek API 适配器 |
| `app/ai/providers/fake.py` | `FakeProvider` | 模拟 Provider（14 种模式） |
| `app/ai/providers/factory.py` | `get_ai_provider()` | Provider 工厂函数 |
| `app/ai/providers/base.py` | `ProviderIdentity` | Provider 身份标识 |
| `app/ai/interfaces.py` | `AIProvider` (Protocol) | Provider 接口协议 |
| `app/ai/configuration.py` | `AIConfigurationService`, `AIAppConfig`, `EffectiveAISettings` | 配置管理 |
| `app/ai/configuration_api_service.py` | `AIConfigurationAPIService` | API 层配置 + 凭据协调 |
| `app/ai/generation_service.py` | `AIQuestionGenerationService` | 题目生成编排服务 |
| `app/api/v1/routes/ai_generation.py` | `generate_candidates()`, `get_generation_ai_provider()` | 生成 API 路由 |
| `app/api/v1/routes/ai_config.py` | `get_ai_config()`, `update_ai_config()` | 配置 API 路由 |
| `app/core/config.py` | `Settings` | 全局配置 |
| `app/services/ai_candidate_service.py` | `AICandidateService` | Candidate 持久化服务 |

---

*报告生成时间: 2026-07-20*
*诊断原则: 只读分析，不修改代码*