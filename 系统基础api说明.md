# 考研错题复习自动化系统 — 基础 API 说明

> 基于 Flask + SQLite3 + 改进 SM-2 算法  
> 文档版本: v2.0（多对多重构）| 更新日期: 2026-06-07

---

## 目录

1. [环境与启动](#1-环境与启动)
2. [数据库设计](#2-数据库设计)
3. [约定规范](#3-约定规范)
4. [知识点 API](#4-知识点-api-knowledge-points)
5. [错题索引 API](#5-错题索引-api-wrong-questions)
6. [综合状态日志 API](#6-综合状态日志-api-daily-logs)
7. [复习与周度总结 API](#7-复习与周度总结-api-reviews)
8. [SM-2 算法说明](#8-sm-2-算法说明)
9. [附录：CURL 示例](#9-附录curl-示例)

---

## 1. 环境与启动

### 1.1 环境要求

| 组件 | 版本 |
|------|------|
| Python | ≥ 3.10 |
| Flask | 3.1.x |
| SQLAlchemy | 2.0.x |
| SQLite3 | 内置 |

### 1.2 启动方式

```bash
# 激活虚拟环境（Windows Git Bash）
source .venv/Scripts/activate

# 启动开发服务器
python app.py

# 服务默认监听 http://127.0.0.1:5000
```

### 1.3 项目结构

```
sm-2-learning-platform/
├── app.py                         # 入口文件
├── app/
│   ├── __init__.py                # Flask 应用工厂
│   ├── config.py                  # 配置模块
│   ├── models/
│   │   ├── __init__.py
│   │   ├── knowledge_point.py     # 知识点模型
│   │   ├── wrong_question.py      # 错题索引模型 + 多对多中间表
│   │   └── daily_log.py           # 综合状态日志模型
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── knowledge_points.py    # 知识点 API
│   │   ├── wrong_questions.py     # 错题索引 API
│   │   ├── daily_logs.py          # 日志 API
│   │   └── reviews.py             # 复习与周度总结 API
│   └── services/
│       ├── __init__.py
│       └── sm2.py                 # SM-2 算法核心
└── instance/
    └── study.db                   # SQLite 数据库（首次运行自动创建）
```

---

## 2. 数据库设计

系统包含三张核心数据表 + 一张多对多中间关系表，遵循 **"不记录非结构化数据"** 原则，只存储结构化索引信息。

> **v2.0 变更**：引入 `question_kp_mapper` 中间表实现错题 ↔ 知识点的多对多关系，  
> 从 `wrong_questions` 表移除了 `kp_id` 外键。一道错题可关联多个原子知识点。

### 2.1 知识点表 (knowledge_points)

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER PK | 自增主键 |
| subject | VARCHAR(64) | 科目（如：数学一、408综合） |
| module | VARCHAR(64) | 模块（如：高等数学、操作系统） |
| name | VARCHAR(128) | 考点名称（原子工具/核心定理级） |
| weight | INTEGER | 权重/分值估算，默认 1 |
| is_completed | BOOLEAN | 首轮学习是否完成 |
| completed_at | DATE | 完成日期（可为空） |

**知识点推荐粒度**：建议拆解到"原子工具/核心定理级"，例如推荐 "等价无穷小代换"、"夹逼准则"、"定积分定义"，不推荐笼统的 "第一章极限"。

### 2.2 错题索引表 (wrong_questions)

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER PK | 自增主键 |
| book_name | VARCHAR(128) | 资料名称（如《李林880题》） |
| page_number | INTEGER | 页码 |
| question_no | VARCHAR(64) | 题号 |
| error_count | INTEGER | 累计错误次数 |
| sm2_ef | FLOAT | SM-2 简易度因子，默认 2.5 |
| sm2_n | INTEGER | 连续复习正确次数，默认 1 |
| sm2_interval | INTEGER | 复习间隔天数，默认 1 |
| next_review | DATE | 下次复习日期 |
| created_at | DATE | 首次录入日期 |

> **v2.0 变更**：移除了 `kp_id` 外键，错题与知识点通过中间表多对多关联。

### 2.3 综合状态日志表 (daily_logs)

| 字段 | 类型 | 说明 |
|------|------|------|
| date | DATE PK | 日期主键 |
| focus_level | INTEGER | 专注度评分 1-5 |
| fatigue_level | INTEGER | 疲劳度评分 1-5 |
| daily_note | TEXT | 一句话心得/卡壳记录 |
| added_errors_count | INTEGER | 当日新增错题数（系统统计） |
| reviewed_count | INTEGER | 当日完成复习题数（系统统计） |

### 2.4 多对多中间表 (question_kp_mapper) — v2.0 新增

| 字段 | 类型 | 说明 |
|------|------|------|
| question_id | INTEGER PK, FK | → wrong_questions.id (ON DELETE CASCADE)  |
| kp_id       | INTEGER PK, FK | → knowledge_points.id (ON DELETE CASCADE)  |

**设计要点：**

- 联合主键 `(question_id, kp_id)` 防止重复绑定
- `ON DELETE CASCADE` 保证删除错题或知识点时自动清理关联记录
- 无需独立模型类，SQLAlchemy 中声明为 `db.Table`

**操作示例（SQLAlchemy ORM 层）：**
```python
# 录入错题时绑定多个知识点
new_question = WrongQuestion(book_name="1800", page_number=45, question_no="12")
new_question.knowledge_points.extend([kp1, kp2, kp3])
db.session.add(new_question)
db.session.commit()

# 通过错题访问知识点
for kp in question.knowledge_points:
    print(kp.name)

# 通过知识点反向访问错题
count = kp.wrong_questions.count()
```

---

## 3. 约定规范

### 3.1 统一响应格式

```json
{
  "code": 0,           // 0=成功, 非0=错误码
  "data": { ... },     // 业务数据
  "msg": "操作成功",   // 可选提示信息
  "total": 42          // 列表接口返回总数
}
```

### 3.2 错误码说明

| 错误码 | 含义 |
|--------|------|
| 0 | 成功 |
| 400 | 请求参数错误 |
| 404 | 资源不存在 |
| 500 | 服务器内部错误 |

### 3.3 日期格式

所有日期字段统一使用 ISO 8601 格式：`YYYY-MM-DD`（如 `2026-06-07`）。

### 3.4 复习反馈三态映射

| 按钮 | 接口参数值 | 映射质量分 q | 含义 |
|------|-----------|-------------|------|
| ✅ 秒杀 | `mastered` | 5 | 完全掌握，大幅拉长复习间隔 |
| 🔄 磕绊 | `hesitated` | 3 | 看答案才懂/粗心，小幅调整 |
| ❌ 又错 | `failed` | 1 | 毫无头绪，触发惩罚重置 |

---

## 4. 知识点 API (knowledge-points)

基础路径：`/api/knowledge-points`

### 4.1 获取知识点列表

```
GET /api/knowledge-points/
```

**查询参数（可选）：**

| 参数 | 类型 | 说明 |
|------|------|------|
| subject | string | 按科目筛选 |
| module | string | 按模块筛选 |
| is_completed | string | `"0"`=未完成, `"1"`=已完成 |

**响应示例：**
```json
{
  "code": 0,
  "data": [
    {
      "id": 1,
      "subject": "数学一",
      "module": "高等数学",
      "name": "矩阵的特征值与特征向量",
      "weight": 3,
      "is_completed": false,
      "completed_at": null
    }
  ],
  "total": 1
}
```

### 4.2 获取单个知识点

```
GET /api/knowledge-points/<kp_id>
```

### 4.3 创建知识点

```
POST /api/knowledge-points/
```

**请求体：**
```json
{
  "subject": "数学一",
  "module": "高等数学",
  "name": "矩阵的特征值与特征向量",
  "weight": 3
}
```

**必填字段：** `subject`, `module`, `name`

### 4.4 更新知识点

```
PUT /api/knowledge-points/<kp_id>
```

**请求体（部分更新）：**
```json
{
  "is_completed": true,
  "weight": 5
}
```

### 4.5 删除知识点

```
DELETE /api/knowledge-points/<kp_id>
```

> 删除知识点时，中间表的关联记录因 `ON DELETE CASCADE` 自动清除，  
> 但关联的错题记录本身不受影响（保留在库中，只是解除知识点绑定）。

### 4.6 获取学习进度

```
GET /api/knowledge-points/progress
```

**响应示例：**
```json
{
  "code": 0,
  "data": {
    "total_knowledge_points": 50,
    "completed_knowledge_points": 12,
    "total_weight": 150,
    "completed_weight": 36,
    "progress_percentage": 24.0,
    "remaining_actions": 114
  }
}
```

> 进度 = (已完成权重和 / 总权重) × 100%  
> `remaining_actions`：距目标还剩的量化动作数，用于渲染"意义感进度条"。

---

## 5. 错题索引 API (wrong-questions)

基础路径：`/api/wrong-questions`

### 5.1 获取错题列表

```
GET /api/wrong-questions/
```

**查询参数（可选）：**

| 参数 | 类型 | 说明 |
|------|------|------|
| kp_ids | string | 按知识点ID筛选，逗号分隔（如 `"1,3"`） |
| book_name | string | 按书名模糊搜索 |
| due_only | string | `"1"` 仅显示到期待复习的 |

> **v2.0 变更**：`kp_id` 改为 `kp_ids`，支持多知识点筛选。

**响应示例：**
```json
{
  "code": 0,
  "data": [
    {
      "id": 1,
      "kp_ids": [1, 2, 3],
      "kp_names": ["等价无穷小代换", "夹逼准则", "定积分定义"],
      "book_name": "李林880题",
      "page_number": 142,
      "question_no": "综合题第3题",
      "error_count": 1,
      "sm2_ef": 2.5,
      "sm2_n": 1,
      "sm2_interval": 1,
      "next_review": "2026-06-07",
      "created_at": "2026-06-07"
    }
  ],
  "total": 1
}
```

> **v2.0 变更**：`kp_id` / `kp_name` 字段替换为 `kp_ids`（列表）和 `kp_names`（列表）。

### 5.2 获取单个错题

```
GET /api/wrong-questions/<wq_id>
```

### 5.3 录入新错题

```
POST /api/wrong-questions/
```

**请求体（v2.0 多对多格式）：**
```json
{
  "book_name": "李林880题",
  "page_number": 142,
  "question_no": "综合题第3题",
  "kp_ids": [1, 2, 3]
}
```

**必填字段：** `book_name`, `page_number`, `question_no`  
**推荐字段：** `kp_ids`（知识点关联列表，至少关联一个知识点）

> **v2.0 变更**：移除了必填字段 `kp_id`，改用可选的 `kp_ids` 列表。  
> 一道题可绑定多个知识点，通过多对多中间表关联。  
> 新错题录入后 `next_review` 默认设为当天（立即进入复习队列）。  
> 系统不存储题目正文或图片，仅记录物理定位信息。

### 5.4 更新错题信息

```
PUT /api/wrong-questions/<wq_id>
```

**请求体：**
```json
{
  "page_number": 99,
  "kp_ids": [1, 3]
}
```

> 当提供 `kp_ids` 时，会**全量替换**该题的知识点关联（原有关联全部解除，替换为新列表）。  
> 若只更新基础字段而不想改动关联，则不要传 `kp_ids`。

### 5.5 删除错题

```
DELETE /api/wrong-questions/<wq_id>
```

> 中间表关联记录因 `ON DELETE CASCADE` 自动清除，无需手动处理。

### 5.6 复习反馈（核心！）

```
POST /api/wrong-questions/<wq_id>/review
```

**请求体：**
```json
{
  "feedback": "mastered"
}
```

**可选反馈值：** `mastered`（秒杀）, `hesitated`（磕绊）, `failed`（又错）

**响应示例（秒杀 -> EF↑, interval↑）：**
```json
{
  "code": 0,
  "data": {
    "question_id": 1,
    "feedback": "mastered",
    "quality": 5,
    "changes": {
      "sm2_n": { "old": 1, "new": 2 },
      "sm2_interval": { "old": 1, "new": 6 },
      "sm2_ef": { "old": 2.5, "new": 2.6 },
      "error_count": 1
    },
    "next_review": "2026-06-13"
  },
  "msg": "复习反馈已记录"
}
```

> 此为系统最核心接口。每次反馈触发 SM-2 算法重新计算下次复习时间。

### 5.7 获取待复习清单

```
GET /api/wrong-questions/due
```

返回 `next_review <= today` 的所有错题，按下次复习日期升序排列。

---

## 6. 综合状态日志 API (daily-logs)

基础路径：`/api/daily-logs`

### 6.1 获取日志列表

```
GET /api/daily-logs/
```

**查询参数（可选）：**

| 参数 | 类型 | 说明 |
|------|------|------|
| start_date | string | 起始日期 YYYY-MM-DD |
| end_date | string | 结束日期 YYYY-MM-DD |
| limit | int | 返回条数上限，默认 31 |

### 6.2 获取指定日期日志

```
GET /api/daily-logs/<date>
```

> `<date>` 格式：`YYYY-MM-DD`

### 6.3 创建/更新日志 (UPSERT)

```
POST /api/daily-logs/
```

**请求体：**
```json
{
  "date": "2026-06-07",
  "focus_level": 4,
  "fatigue_level": 2,
  "daily_note": "线性代数特征值部分卡壳",
  "added_errors_count": 3,
  "reviewed_count": 15
}
```

**必填字段：** `focus_level`, `fatigue_level`

> 接口为 UPSERT 语义：同一日期已存在记录则更新，不存在则创建。  
> `date` 字段可选，默认使用当天日期。

---

## 7. 复习与周度总结 API (reviews)

基础路径：`/api/reviews`

### 7.1 生成《今日作战清单》

```
GET /api/reviews/daily-tasks
```

自动组合当日待复习错题 + 建议攻克知识点，用于晨间打印。

**响应示例（v2.0 新增 hot_kps）：**
```json
{
  "code": 0,
  "data": {
    "date": "2026-06-07",
    "due_review_count": 3,
    "due_questions": [ ... ],
    "today_knowledge_points": [ ... ],
    "target_kps": ["PV操作", "等价无穷小代换", "夹逼准则"],
    "hot_kps": [
      {"name": "夹逼准则", "count": 2},
      {"name": "等价无穷小代换", "count": 2}
    ]
  },
  "msg": "今日需复习 3 道错题，攻克 5 个新知识点"
}
```

> **v2.0 新增** `hot_kps`：多对多关系下，统计今日错题中"高频盲区"知识点，  
> 出现次数越高说明该知识点在待复习队列中越突出。

### 7.2 生成周度学习总结

```
GET /api/reviews/weekly-summary
```

默认取最近 7 天数据，v2.0 新增 **高频共现知识点网络** 分析。

**返回结构：**

| 字段                | 说明                         |
|---------------------|------------------------------|
| summary.metrics     | 周度学习指标统计             |
| summary.error_books | 错误集中的书籍排行           |
| summary.hot_kps     | 高频知识点排名（新增）       |
| summary.top_co_occur| 高频共现知识点对（新增）     |
| summary.daily_logs  | 每日日志详情                 |
| llm_prompt_data     | 专为大模型分析拼装的 JSON 数据 |

**LLM Prompt 数据示例（v2.0 增强版）：**
```json
{
  "metrics": {
    "新增错题数": 14,
    "复习题数": 45,
    "攻克知识点": 8
  },
  "error_books": [
    "《张宇1000题》",
    "《王道数据结构》"
  ],
  "hot_knowledge_points": [
    {"name": "夹逼准则", "count": 5},
    {"name": "定积分定义", "count": 4}
  ],
  "top_co_occurrence_pairs": [
    {"kp_a": "定积分定义", "kp_b": "夹逼准则", "count": 3}
  ],
  "daily_logs": [
    {
      "date": "06-04",
      "focus": 2,
      "fatigue": 5,
      "note": "图算法极度卡壳"
    }
  ]
}
```

> **v2.0 新增** `hot_knowledge_points` 和 `top_co_occurrence_pairs`：  
> 基于多对多关系，系统能识别同时出现在一道题中的知识点组合（共现网络），  
> 从而让大模型诊断出"单项公式过关但跨工具综合调用存在瓶颈"这类深层问题。

---

## 8. SM-2 算法说明

### 8.1 质量分映射

| 用户反馈 | 质量分 q | 含义 |
|---------|---------|------|
| mastered | 5 | 完全掌握 |
| hesitated | 3 | 部分遗忘 |
| failed | 1 | 完全遗忘 |

### 8.2 简易度因子更新

```
EF_new = EF_old + (0.1 - (5 - q) × (0.08 + (5 - q) × 0.02))
```

约束：`EF_new ≥ 1.3`

### 8.3 复习间隔计算

```
n = 1  →  interval = 1
n = 2  →  interval = 6
n ≥ 3  →  interval = ceil(I(n-1) × EF)
```

### 8.4 惩罚规则

当 `q < 3`（即反馈为 `failed`）时：
- `n` 重置为 1
- `interval` 重置为 1（明天继续复习）
- `error_count + 1`

### 8.5 算法验证数据

| 场景 | n | interval | EF | q | 结果 (n/interval/EF) |
|------|---|----------|----|---|---------------------|
| 首次秒杀 | 1 | 1 | 2.5 | 5 | n=2, interval=6, EF=2.60 |
| 二次秒杀 | 2 | 6 | 2.6 | 5 | n=3, interval=17, EF=2.70 |
| 三次秒杀 | 3 | 15 | 2.6 | 5 | n=4, interval=41, EF=2.70 |
| 又错重置 | 3 | 7 | 2.5 | 1 | n=1, interval=1, EF=1.96 |

---

## 9. 附录：CURL 示例

```bash
# 1. 创建知识点
curl -X POST http://127.0.0.1:5000/api/knowledge-points/ \
  -H "Content-Type: application/json" \
  -d '{"subject":"数学一","module":"高等数学","name":"极限与连续","weight":2}'

# 2. 录入错题（多对多关联 3 个知识点）
curl -X POST http://127.0.0.1:5000/api/wrong-questions/ \
  -H "Content-Type: application/json" \
  -d '{"book_name":"李林880题","page_number":142,"question_no":"第3题","kp_ids":[1,2,3]}'

# 3. 复习反馈（秒杀）
curl -X POST http://127.0.0.1:5000/api/wrong-questions/1/review \
  -H "Content-Type: application/json" \
  -d '{"feedback":"mastered"}'

# 4. 复习反馈（又错）
curl -X POST http://127.0.0.1:5000/api/wrong-questions/1/review \
  -H "Content-Type: application/json" \
  -d '{"feedback":"failed"}'

# 5. 按知识点筛选错题（多对多）
curl "http://127.0.0.1:5000/api/wrong-questions/?kp_ids=1,3"

# 6. 获取今日待复习清单
curl http://127.0.0.1:5000/api/wrong-questions/due

# 7. 获取今日作战清单（含 hot_kps 高频盲区分析）
curl http://127.0.0.1:5000/api/reviews/daily-tasks

# 8. 录入每日日志
curl -X POST http://127.0.0.1:5000/api/daily-logs/ \
  -H "Content-Type: application/json" \
  -d '{"focus_level":4,"fatigue_level":2,"daily_note":"今日状态不错"}'

# 9. 获取周度总结（含高频共现知识点网络）
curl http://127.0.0.1:5000/api/reviews/weekly-summary

# 10. 查询学习进度
curl http://127.0.0.1:5000/api/knowledge-points/progress

# 11. 更新错题的知识点关联（全量替换）
curl -X PUT http://127.0.0.1:5000/api/wrong-questions/1 \
  -H "Content-Type: application/json" \
  -d '{"kp_ids":[1,3],"page_number":99}'
```

---

> **文档维护说明**：本文档与代码同步更新。当 API 或数据库结构发生变更时，请同时更新本文档的对应章节。
