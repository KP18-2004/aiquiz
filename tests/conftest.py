from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from aiquiz.app import create_app
from aiquiz.models import AnswerChoice, Question, ReferenceMaterial
from aiquiz.services.quiz_generator import GeneratedQuiz
from aiquiz.storage.repository import Repository


def sample_questions() -> list[Question]:
    questions = []
    for index in range(1, 6):
        questions.append(
            Question(
                id=None,
                quiz_id=None,
                position=index,
                prompt=f"Question {index}?",
                correct_label="A",
                explanation=f"Explanation {index}.",
                choices=[
                    AnswerChoice(None, None, "A", f"Correct {index}"),
                    AnswerChoice(None, None, "B", f"Wrong {index} B"),
                    AnswerChoice(None, None, "C", f"Wrong {index} C"),
                    AnswerChoice(None, None, "D", f"Wrong {index} D"),
                ],
            )
        )
    return questions


class FakeGenerator:
    def generate(self, topic: str) -> GeneratedQuiz:
        return GeneratedQuiz(
            topic_text=topic,
            grounding_status="grounded",
            reference=ReferenceMaterial(
                id=None,
                topic_id=None,
                source_title="Sample Source",
                source_url="https://example.test/source",
                summary="Reference summary",
                retrieval_status="grounded",
            ),
            questions=sample_questions(),
        )


@pytest.fixture()
def repository(tmp_path: Path) -> Repository:
    repo = Repository(tmp_path / "test.db")
    repo.init_db()
    return repo


@pytest.fixture()
def app(repository: Repository):
    return create_app(repository=repository, quiz_generator=FakeGenerator())


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def ready_quiz_id(repository: Repository) -> int:
    return repository.create_quiz(
        topic_text="Photosynthesis",
        normalized_topic="Photosynthesis",
        reference=ReferenceMaterial(None, None, "Source", "https://example.test", "Summary", "grounded"),
        questions=sample_questions(),
        grounding_status="grounded",
    )
