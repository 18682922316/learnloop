from app.models.entities import QuestionType
from app.services.scoring import is_correct, grade_attempt
from app.models.entities import Question, Dimension
from unittest.mock import MagicMock


def test_single_choice_correct():
    assert is_correct("B", "B", QuestionType.single_choice)


def test_single_choice_wrong():
    assert not is_correct("A", "B", QuestionType.single_choice)


def test_multiple_choice_exact():
    assert is_correct(["A", "C"], ["A", "C"], QuestionType.multiple_choice)


def test_multiple_choice_partial_zero():
    assert not is_correct(["A"], ["A", "C"], QuestionType.multiple_choice)


def test_multiple_choice_extra_zero():
    assert not is_correct(["A", "B", "C"], ["A", "C"], QuestionType.multiple_choice)
