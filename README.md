# SM-2 学习平台

基于 SM-2 间隔重复算法的错题复习与知识点学习系统。支持多科目目标分管理、富文本错题录入、移动端看板、周度总结和 PDF 导出。

## 功能概览

- **📋 复习看板** — 移动端优先的今日待复习错题列表，右滑快速反馈（掌握/模糊/做错）
- **📝 每日打卡** — 复习清单 + 专注度/疲劳度记录
- **✏️ 富文本错题录入** — Tiptap 编辑器，支持 `@知识点` `#技巧` `*错误类型` `+书名` 联想输入
- **📊 周度总结** — 复习统计、热点知识点、共现分析、LLM 提示生成
- **🎯 科目目标分** — 各科目标分管理，基于知识点权重和掌握度的自适应进度计算
- **📥 PDF 导出** — 每日/每周复习清单导出（html2canvas + jsPDF，中文安全）
- **📥 Excel 导入** — 知识点和错题的批量模板下载、预览、确认导入
- **🔒 访问认证** — 部署时设置密码，Session 签名 Cookie 鉴权

## 技术栈

| 层级 | 技术 |
|------|------|
| 前端 | Vue 3.5 + TypeScript + Vite 8 + Vue Router 5 |
| 编辑器 | Tiptap (ProseMirror) + Mention 扩展 |
| 后端 | Flask + Flask-SQLAlchemy + SQLite3 |
| 部署 | Docker (Node 20 → Python 3.11 多阶段构建) |

## 快速开始

### 方式一：本地开发

```bash
# 1. 后端
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 2. 前端
cd frontend-app
npm install
npm run build                    # 构建前端到 dist/
cd ..

# 3. 设置访问密码
python deploy.py

# 4. 启动
flask run --debug                # 访问 http://localhost:5000
```

### 方式二：Docker 部署

```bash
# 1. 设置访问密码（生成 .password_hash 和 .env）
python deploy.py

# 2. 构建并启动
docker compose up -d

# 3. 查看日志
docker compose logs -f

# 访问 http://localhost:5000
```

首次访问会显示登录页面，输入部署时设置的密码即可进入系统。

### 部署脚本

```bash
python deploy.py              # 交互式设置密码
python deploy.py --reset      # 重置密码
python deploy.py --check      # 检查部署状态
```

## 项目结构

```
├── app/                          # Flask 后端
│   ├── models/                   # 数据模型（SQLAlchemy）
│   │   ├── subject.py            # 科目
│   │   ├── knowledge_point.py    # 知识点
│   │   ├── wrong_question.py     # 错题（SM-2）
│   │   ├── book.py               # 书名
│   │   ├── skill.py              # 技巧
│   │   ├── error_type.py         # 错误类型
│   │   ├── module.py             # 模块
│   │   └── daily_log.py          # 每日日志
│   ├── routes/                   # API 路由
│   │   ├── auth.py               # 认证
│   │   ├── reviews.py            # 每日/每周总结
│   │   └── ...
│   └── services/
│       ├── sm2.py                # SM-2 算法
│       └── excel_import.py       # Excel 导入
├── frontend-app/                 # Vue 3 前端
│   └── src/
│       ├── components/tiptap/    # Tiptap 编辑器组件
│       ├── views/                # 页面
│       └── api/                  # API 客户端
├── deploy.py                     # 部署脚本
├── Dockerfile                    # 多阶段构建
├── docker-compose.yml
└── requirements.txt
```

## API 概览

| 端点 | 说明 |
|------|------|
| `POST /api/auth/login` | 密码登录 |
| `GET /api/auth/status` | 认证状态 |
| `GET/POST/PUT/DELETE /api/subjects/` | 科目 CRUD |
| `GET/POST/PUT/DELETE /api/knowledge-points/` | 知识点 CRUD |
| `GET/POST/PUT/DELETE /api/wrong-questions/` | 错题 CRUD |
| `POST /api/wrong-questions/:id/review` | 复习反馈 |
| `GET /api/reviews/daily-tasks` | 今日复习清单 |
| `GET /api/reviews/weekly-summary` | 周度总结 |

完整 API 文档参见 [系统基础api说明.md](系统基础api说明.md)。

## License

MIT © zhuzilin
