# LearnLoop（知识学习-自测-反馈循环系统）

基于需求规格书 **v1.1** 实现的 Web 应用：自学手册 → 限时自测 → 自动评分报告 → 薄弱点补考，支持题库沉淀与用户画像可视化。

## 功能对照（P0）

| 模块 | 说明 |
|------|------|
| 学习单元 | 场景 1/2 创建、`mode_1` / `mode_2` 考试模式、状态机 |
| 自学手册 | 三章 Markdown、免责声明、异步生成 |
| 考试 | 随机组卷、题库优先、倒计时、保存进度、单选/多选严格评分 |
| 报告 | KP 雷达/分维度柱状、逐题解析与错因分析 |
| 补考 | 仅 weak/unknown KP，最多 3 轮 |
| 画像 | 用户维度趋势与统计 |
| LLM | OpenAI 兼容 API；默认 `mock` 无需密钥即可演示 |

## 快速开始

### 后端

```bash
cd backend
export PYTHONPATH=.
# 可选：cp .env.example .env 并设置 LLM_API_KEY
python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 前端

```bash
cd frontend
npm install
npm run dev
```

浏览器打开 http://localhost:3000

### 环境变量

| 变量 | 默认 | 说明 |
|------|------|------|
| `LLM_PROVIDER` | `mock` | `openai` 使用真实 LLM |
| `LLM_API_KEY` | 空 | OpenAI 兼容密钥 |
| `PASS_SCORE_RATIO` | `0.90` | 通过线 |
| `SUBMIT_ON_TIMEOUT` | `auto` | 超时自动交卷 |

## 项目结构

```
backend/     FastAPI + SQLAlchemy (SQLite)
frontend/    Next.js 15 响应式 UI
docs/        规格摘要
```

## API（节选）

- `POST /api/units` — 创建学习单元
- `GET /api/units/{id}/manual` — 手册
- `POST /api/units/{id}/exams` — 组卷
- `POST /api/attempts/{id}/submit` — 交卷
- `GET /api/profile/user` — 用户画像

完整列表见规格书 §6.2。

## 测试

```bash
cd backend && PYTHONPATH=. python3 -m pytest tests/ -q
```

## 许可证

Apache 2.0
