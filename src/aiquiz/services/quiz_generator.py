from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from aiquiz.config import UserSafeError
from aiquiz.models import AnswerChoice, Question, ReferenceMaterial
from aiquiz.services.retrieval import RetrievalResult, WikipediaRetriever


class QuizValidationError(UserSafeError):
    pass


@dataclass(frozen=True)
class GeneratedQuiz:
    topic_text: str
    grounding_status: str
    reference: ReferenceMaterial
    questions: list[Question]


class QuizGenerationService:
    def __init__(self, retriever: WikipediaRetriever, llm_client: Any) -> None:
        self.retriever = retriever
        self.llm_client = llm_client

    def generate(self, topic: str) -> GeneratedQuiz:
        retrieval = self.retriever.retrieve(topic)
        grounding_status = "grounded" if retrieval.retrieval_status == "grounded" else "ungrounded"
        raw_questions = self.llm_client.generate_questions(topic, retrieval.summary, grounding_status)
        questions = validate_generated_questions(raw_questions)
        reference = reference_from_retrieval(retrieval)
        return GeneratedQuiz(topic, grounding_status, reference, questions)


def reference_from_retrieval(retrieval: RetrievalResult) -> ReferenceMaterial:
    return ReferenceMaterial(
        id=None,
        topic_id=None,
        source_title=retrieval.source_title,
        source_url=retrieval.source_url,
        summary=retrieval.summary,
        retrieval_status=retrieval.retrieval_status,
    )


def validate_generated_questions(raw_questions: list[dict[str, Any]]) -> list[Question]:
    if len(raw_questions) != 5:
        raise QuizValidationError("AI response did not contain exactly five questions.")

    questions: list[Question] = []
    for index, item in enumerate(raw_questions, start=1):
        prompt = str(item.get("prompt") or "").strip()
        correct_label = str(item.get("correct_label") or "").strip().upper()
        explanation = str(item.get("explanation") or "").strip()
        choices_raw = item.get("choices")
        if not prompt:
            raise QuizValidationError("A generated question is missing prompt text.")
        if correct_label not in {"A", "B", "C", "D"}:
            raise QuizValidationError("A generated question has an invalid correct answer.")
        if not explanation:
            raise QuizValidationError("A generated question is missing an explanation.")
        if not isinstance(choices_raw, dict):
            raise QuizValidationError("A generated question is missing answer choices.")

        labels = ["A", "B", "C", "D"]
        choices: list[AnswerChoice] = []
        seen_text: set[str] = set()
        for label in labels:
            text = str(choices_raw.get(label) or "").strip()
            if not text:
                raise QuizValidationError("A generated question has an empty answer choice.")
            normalized = text.casefold()
            if normalized in seen_text:
                raise QuizValidationError("A generated question has duplicate answer choices.")
            seen_text.add(normalized)
            choices.append(AnswerChoice(id=None, question_id=None, label=label, text=text))

        questions.append(
            Question(
                id=None,
                quiz_id=None,
                position=index,
                prompt=prompt,
                correct_label=correct_label,
                explanation=explanation,
                choices=choices,
            )
        )
    return questions
