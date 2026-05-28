"""LLM integration: OpenAI-compatible API with mock fallback for offline dev."""

from __future__ import annotations

import json
import logging
from typing import Any

import httpx

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class LLMError(Exception):
    pass


async def chat_json(system: str, user: str, schema_hint: str | None = None) -> dict[str, Any]:
    if settings.llm_provider == "mock" or not settings.llm_api_key:
        return _mock_parse(user, schema_hint)
    return await _openai_json(system, user)


async def chat_text(system: str, user: str) -> str:
    if settings.llm_provider == "mock" or not settings.llm_api_key:
        return _mock_text(user)
    return await _openai_text(system, user)


async def _openai_json(system: str, user: str) -> dict[str, Any]:
    payload = {
        "model": settings.llm_model,
        "messages": [
            {"role": "system", "content": system + "\nRespond with valid JSON only."},
            {"role": "user", "content": user},
        ],
        "response_format": {"type": "json_object"},
        "temperature": 0.4,
    }
    headers = {"Authorization": f"Bearer {settings.llm_api_key}"}
    async with httpx.AsyncClient(timeout=settings.llm_timeout_sec) as client:
        resp = await client.post(
            f"{settings.llm_api_base.rstrip('/')}/chat/completions",
            json=payload,
            headers=headers,
        )
        resp.raise_for_status()
        content = resp.json()["choices"][0]["message"]["content"]
    try:
        return json.loads(content)
    except json.JSONDecodeError as e:
        raise LLMError(f"Invalid JSON from LLM: {e}") from e


async def _openai_text(system: str, user: str) -> str:
    payload = {
        "model": settings.llm_model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": 0.5,
    }
    headers = {"Authorization": f"Bearer {settings.llm_api_key}"}
    async with httpx.AsyncClient(timeout=settings.llm_timeout_sec) as client:
        resp = await client.post(
            f"{settings.llm_api_base.rstrip('/')}/chat/completions",
            json=payload,
            headers=headers,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]


def _mock_text(user: str) -> str:
    if "错因" in user or "error" in user.lower():
        return "你将相关概念混淆；建议回顾手册中对应章节并区分关键术语。"
    return "（Mock 分析）"


def _mock_parse(user: str, schema_hint: str | None) -> dict[str, Any]:
    if schema_hint == "knowledge_points" or "knowledge_points" in user:
        return _mock_knowledge_points(user)
    if schema_hint == "questions" or '"questions"' in user:
        return _mock_questions(user)
    return {}


def _extract_topic(user: str) -> str:
    for line in user.splitlines():
        if "主题" in line or "topic" in line.lower():
            parts = line.split(":", 1)
            if len(parts) == 2:
                return parts[1].strip()[:80]
    return "学习目标"


def _mock_knowledge_points(user: str) -> dict[str, Any]:
    topic = _extract_topic(user)
    dims = ["concept", "principle", "application"]
    kps = []
    for i in range(1, 11):
        kps.append(
            {
                "kp_id": f"kp_{i:03d}",
                "name": f"{topic} — 知识点 {i}",
                "dimension": dims[(i - 1) % 3],
                "summary": f"关于 {topic} 的可检验要点 {i}",
                "is_core": i <= 6,
            }
        )
    return {"knowledge_points": kps}


def _mock_questions(user: str) -> dict[str, Any]:
    import re

    count_match = re.search(r"(\d+)\s*道题", user)
    count = int(count_match.group(1)) if count_match else 20
    count = min(max(count, 10), 30)
    questions = []
    for i in range(1, count + 1):
        is_multi = i % 4 == 0
        questions.append(
            {
                "type": "multiple_choice" if is_multi else "single_choice",
                "stem": f"（Mock）第 {i} 题：以下关于本主题的说法，哪项正确？",
                "options": [
                    {"key": "A", "text": "选项 A"},
                    {"key": "B", "text": "选项 B"},
                    {"key": "C", "text": "选项 C"},
                    {"key": "D", "text": "选项 D"},
                ],
                "correct_answer": ["A", "C"] if is_multi else "B",
                "explanation": "Mock 解析：正确理解核心定义与边界。",
                "kp_ids": [f"kp_{((i - 1) % 10) + 1:03d}"],
                "dimension": ["concept", "principle", "application"][(i - 1) % 3],
            }
        )
    return {"questions": questions}


def build_manual_markdown(
    topic: str,
    difficulty: str | None,
    exam_points: list[str] | None,
    reference_materials: str | None,
    scene2: bool,
) -> str:
    diff = difficulty or "intermediate"
    points_block = ""
    if exam_points:
        points_block = "\n".join(f"- {p}" for p in exam_points)
    ref_block = ""
    if reference_materials:
        ref_block = f"\n\n> **参考资料摘要**（用户优先）\n\n{reference_materials[:2000]}"
    conflict = ""
    if scene2 and reference_materials:
        conflict = "\n> ⚠️ 若 AI 推断与参考资料冲突，请以用户资料为准并自行核对。\n"

    return f"""# {topic} — 自学手册

> 预计阅读时间：由主题与难度决定 · 难度：{diff}
> **免责声明**：内容由 AI 生成，仅供参考，请结合权威资料核对。{conflict}

## 1. 概念
### 1.1 核心定义
{topic} 的基本定义、边界及与相近概念的区别（可检验陈述）。

### 1.2 关键术语
首次出现的术语给出简短定义。

## 2. 原理
### 2.1 工作机制
说明「为什么如此」及关键假设。

### 2.2 因果与约束
影响结论的前提条件与常见误区。

## 3. 应用实例
### 3.1 典型场景
步骤、输入输出与常见坑。

### 3.2 实践要点
将概念与原理迁移到新场景的 checklist。

{ref_block}

## 用户考点（场景 2）
{points_block or "（默认由 AI 从主题推导）"}

## 知识点索引
| kp_id | 名称 | 维度 | 摘要 |
|-------|------|------|------|
| kp_001 | {topic} 核心概念 | concept | 可独立考察的定义 |
| kp_002 | 原理机制 | principle | 机制与假设 |
| kp_003 | 应用实践 | application | 场景化应用 |
"""
