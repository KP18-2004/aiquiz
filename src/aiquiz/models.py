from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime


@dataclass(frozen=True)
class QuizTopic:
    id: int | None
    text: str
    normalized_text: str
    validation_status: str = "valid"
    created_at: str | None = None


@dataclass(frozen=True)
class ReferenceMaterial:
    id: int | None
    topic_id: int | None
    source_title: str
    source_url: str
    summary: str
    retrieval_status: str
    retrieved_at: str | None = None


@dataclass(frozen=True)
class AnswerChoice:
    id: int | None
    question_id: int | None
    label: str
    text: str


@dataclass(frozen=True)
class Question:
    id: int | None
    quiz_id: int | None
    position: int
    prompt: str
    correct_label: str
    explanation: str
    choices: list[AnswerChoice] = field(default_factory=list)


@dataclass(frozen=True)
class Quiz:
    id: int | None
    topic: QuizTopic
    status: str
    grounding_status: str
    generation_error: str | None = None
    created_at: str | None = None
    references: list[ReferenceMaterial] = field(default_factory=list)
    questions: list[Question] = field(default_factory=list)


@dataclass(frozen=True)
class AttemptAnswer:
    id: int | None
    attempt_id: int | None
    question_id: int
    selected_label: str
    is_correct: bool


@dataclass(frozen=True)
class QuizAttempt:
    id: int | None
    quiz_id: int
    score: int
    total_questions: int = 5
    submitted_at: str | None = None
    answers: list[AttemptAnswer] = field(default_factory=list)


@dataclass(frozen=True)
class QuizHistory:
    attempt_id: int
    topic_text: str
    score: int
    total_questions: int
    submitted_at: str
    grounding_status: str


@dataclass(frozen=True)
class ReviewQuestion:
    question_id: int
    position: int
    prompt: str
    choices: list[AnswerChoice]
    selected_label: str
    correct_label: str
    is_correct: bool
    explanation: str


@dataclass(frozen=True)
class ReviewSummary:
    quiz_id: int
    attempt_id: int
    topic_text: str
    score: int
    total_questions: int
    submitted_at: str
    grounding_status: str
    questions: list[ReviewQuestion]


def utc_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")
