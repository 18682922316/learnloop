"""Objective scoring and mastery updates per SRS §3.3–3.4."""

from __future__ import annotations

from typing import Any

from app.config import get_settings
from app.models.entities import Dimension, KnowledgePoint, MasteryStatus, Question, QuestionType

settings = get_settings()


def normalize_answer(answer: Any, qtype: QuestionType) -> set[str] | str | None:
    if answer is None or answer == "" or answer == []:
        return set() if qtype == QuestionType.multiple_choice else None
    if qtype == QuestionType.multiple_choice:
        if isinstance(answer, str):
            return {answer}
        return set(sorted(str(a) for a in answer))
    if isinstance(answer, list):
        return answer[0] if answer else None
    return str(answer)


def is_correct(user_answer: Any, correct: Any, qtype: QuestionType) -> bool:
    ua = normalize_answer(user_answer, qtype)
    if qtype == QuestionType.multiple_choice:
        if isinstance(correct, str):
            correct_set = {correct}
        else:
            correct_set = set(sorted(str(c) for c in correct))
        return ua == correct_set and len(correct_set) >= 2
    return ua == str(correct)


def grade_attempt(
    questions: list[Question],
    answers: dict[str, Any],
) -> tuple[int, int, list[dict[str, Any]]]:
    details: list[dict[str, Any]] = []
    correct = 0
    for q in questions:
        user_ans = answers.get(q.question_id)
        ok = is_correct(user_ans, q.correct_answer, q.type)
        if ok:
            correct += 1
        details.append(
            {
                "question_id": q.question_id,
                "user_answer": user_ans,
                "is_correct": ok,
                "correct_answer": q.correct_answer,
                "type": q.type.value,
            }
        )
    return correct, len(questions), details


def update_mastery_from_round(
    knowledge_points: list[KnowledgePoint],
    questions: list[Question],
    grade_details: list[dict[str, Any]],
) -> None:
    kp_questions: dict[str, list[bool]] = {kp.kp_id: [] for kp in knowledge_points}
    q_map = {q.question_id: q for q in questions}
    for d in grade_details:
        q = q_map.get(d["question_id"])
        if not q:
            continue
        for kid in q.kp_ids:
            if kid in kp_questions:
                kp_questions[kid].append(d["is_correct"])

    for kp in knowledge_points:
        results = kp_questions.get(kp.kp_id, [])
        if not results:
            continue
        if all(results):
            kp.mastery_status = MasteryStatus.mastered
        else:
            kp.mastery_status = MasteryStatus.weak


def check_pass(
    score_ratio: float,
    knowledge_points: list[KnowledgePoint],
    questions: list[Question],
    grade_details: list[dict[str, Any]],
) -> bool:
    if score_ratio < settings.pass_score_ratio:
        return False
    core_kps = [kp for kp in knowledge_points if kp.is_core]
    q_map = {q.question_id: q for q in questions}
    correct_qids = {d["question_id"] for d in grade_details if d["is_correct"]}
    for kp in core_kps:
        covered_correct = False
        for q in questions:
            if q.question_id in correct_qids and kp.kp_id in q.kp_ids:
                covered_correct = True
                break
        if not covered_correct:
            return False
    return True


def dimension_stats(
    questions: list[Question],
    grade_details: list[dict[str, Any]],
) -> dict[str, dict[str, int]]:
    stats: dict[str, dict[str, int]] = {
        Dimension.concept.value: {"correct": 0, "total": 0},
        Dimension.principle.value: {"correct": 0, "total": 0},
        Dimension.application.value: {"correct": 0, "total": 0},
    }
    q_map = {q.question_id: q for q in questions}
    for d in grade_details:
        q = q_map[d["question_id"]]
        dim = q.dimension.value
        stats[dim]["total"] += 1
        if d["is_correct"]:
            stats[dim]["correct"] += 1
    return stats
