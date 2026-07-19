# 泽洋初中数学学习系统
# DeepSeek接口设计说明 v1.0

---

# 一、设计目标

本文档用于定义系统与DeepSeek AI服务之间的接口规范。

目标：

通过DeepSeek实现：

- AI生成数学题。
- AI批改学生答案。
- AI生成变式训练题。
- AI学习建议分析。

同时保证：

- 数据格式稳定。
- 调用成本可控。
- API Key安全。
- AI输出可验证。

---

# 二、AI服务定位

系统中的AI不是替代软件逻辑，而是提供智能能力。

架构：

```text
用户操作

↓

业务服务层

↓

AI服务层

↓

DeepSeek API

↓

结构化结果

↓

系统处理

```

---

# 三、AI服务模块


系统建立统一AI服务接口：

```text
AIService
```

包含：

---

## 1. 出题服务

方法：

```text
generateQuestions()
```

用途：

生成数学练习。


---

## 2. 批改服务

方法：

```text
gradeAnswer()
```

用途：

分析学生答案。


---

## 3. 变式题服务

方法：

```text
generateVariantQuestions()
```

用途：

根据错题生成类似训练。


---

## 4. 连接测试服务

方法：

```text
testConnection()
```

用途：

验证API Key有效性。


---

# 四、DeepSeek配置设计


## 用户配置内容


设置页面输入：

- API Key
- 模型名称
- 接口地址
- 超时时间


---

## 默认配置


模型：

由系统配置。


支持未来切换：

- DeepSeek Chat
- DeepSeek Reasoner


---

# 五、API Key安全设计


## 原则

API Key属于用户私密配置。


禁止：

- 写入代码。
- 提交GitHub。
- 输出日志。
- 导出数据。


---

## 保存方式


第一版：

本地加密保存。


未来：

使用系统安全存储。


例如：

Windows：

凭据管理器。


---

# 六、AI出题接口


接口名称：

```text
generateQuestions
```


---

## 请求结构


```json
{
"studentGrade":"初三",

"topic":"函数",

"knowledgePoint":"二次函数顶点",

"questionType":[
"choice",
"solution"
],

"difficulty":"medium",

"count":10,

"excludeHash":[
"abc123"
]
}
```


---

# 七、AI出题返回结构


要求：

严格JSON。


格式：

```json
{
"questions":[
{
"id":"",

"grade":"",

"topic":"",

"knowledgePoint":"",

"type":"choice",

"difficulty":"medium",

"content":"",

"options":[],

"answer":"",

"explanation":"",

"scoringCriteria":"",

"commonMistakes":[]
}
]
}
```

---

# 八、AI批改接口


接口：

```text
gradeAnswer
```


---

## 请求结构


```json
{
"question":{

"content":""

},

"studentAnswer":"",

"standardAnswer":"",

"scoringCriteria":"",

"knowledgePoint":""
}
```

---

## 返回结构


```json
{
"score":8,

"maxScore":10,

"isCorrect":false,

"analysis":"",

"wrongReason":"",

"correctSteps":[],

"suggestions":""
}
```

---

# 九、AI变式题接口


接口：

```text
generateVariantQuestions
```


---

## 输入


```json
{
"originalQuestion":"",

"knowledgePoint":"",

"difficulty":"",

"errorReason":""
}
```


---

## 输出


返回：

新的同类题。

要求：

- 同知识点。
- 同难度。
- 不完全重复。


---

# 十、AI连接测试接口


用途：

用户输入Key后测试。


流程：

```text
输入Key

↓

发送简单请求

↓

DeepSeek返回

↓

判断成功

↓

保存配置

```


返回：

成功：

```json
{
"success":true
}
```


失败：

```json
{
"success":false,

"message":"API Key无效"
}
```

---

# 十一、AI调用流程


完整流程：

```text
用户请求

↓

系统生成Prompt

↓

调用DeepSeek

↓

接收返回

↓

JSON解析

↓

字段检查

↓

内容验证

↓

保存数据库

↓

展示用户

```

---

# 十二、AI输出验证


AI返回后必须检查：


## 1. 格式验证


检查：

- JSON合法。
- 字段完整。


---

## 2. 内容验证


检查：

- 年级是否正确。
- 知识点是否正确。
- 难度是否匹配。


---

## 3. 重复验证


使用：

contentHash


流程：

```text
AI生成

↓

计算Hash

↓

数据库查询

↓

重复

↓

重新生成

```

---

# 十三、失败处理机制


## AI超时


处理：

- 自动重试一次。
- 提示用户。


---

## 返回格式错误


处理：

1. 重新请求。
2. 降低复杂度。
3. 记录失败日志。


---

## 网络失败


处理：

- 保存用户输入。
- 提供重新连接。


---

# 十四、Token成本控制


设计原则：

避免无意义调用。


---

## 出题

不要发送：

完整题库。


只发送：

- 年级。
- 专题。
- 知识点。
- 规则。


---

## 批改

只发送：

- 当前题目。
- 学生答案。
- 评分标准。


---

## 缓存

保存：

- 已生成题目。
- AI解析结果。


避免重复调用。


---

# 十五、AI日志设计


所有调用记录：

保存：

AILog


记录：

- 调用类型。
- 时间。
- 是否成功。
- 消耗情况。


---

不记录：

API Key。

---

# 十六、AI服务扩展设计


未来支持：

切换模型：

```text
AIService

↓

DeepSeek

↓

OpenAI

↓

本地模型

```

页面无需修改。


---

# 十七、第一版实现范围


实现：

✓ DeepSeek Key配置

✓ 连接测试

✓ AI出题接口

✓ AI批改接口

✓ AI变式题接口


暂不实现：

- 多模型自动切换。
- AI自主学习。
- 自动训练模型。


---

# 十八、接口设计原则总结


第一：

AI负责智能，不负责业务规则。


第二：

所有AI输出必须经过系统验证。


第三：

结构化输出优先。


第四：

减少无效调用，控制成本。


第五：

保持AI服务可替换。

---

最终架构：

```text
学习系统

↓

AI Service

↓

DeepSeek

↓

结构化数据

↓

学习闭环

```