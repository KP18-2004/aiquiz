from __future__ import annotations

import sqlite3
from pathlib import Path

from aiquiz.models import (
    AnswerChoice,
    AttemptAnswer,
    Question,
    Quiz,
    QuizAttempt,
    QuizHistory,
    QuizTopic,
    ReferenceMaterial,
    ReviewQuestion,
    ReviewSummary,
    utc_now,
)


class Repository:
    def __init__(self, db_path: Path | str) -> None:
        self.db_path = Path(db_path)

    def connect(self) -> sqlite3.Connection:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def init_db(self) -> None:
        schema_path = Path(__file__).with_name("schema.sql")
        with self.connect() as conn:
            conn.executescript(schema_path.read_text(encoding="utf-8"))

    def create_quiz(
        self,
        topic_text: str,
        normalized_topic: str,
        reference: ReferenceMaterial,
        questions: list[Question],
        grounding_status: str,
    ) -> int:
        now = utc_now()
        with self.connect() as conn:
            topic_id = conn.execute(
                "INSERT INTO topics (text, normalized_text, validation_status, created_at) VALUES (?, ?, ?, ?)",
                (topic_text, normalized_topic, "valid", now),
            ).lastrowid
            conn.execute(
                """
                INSERT INTO reference_material
                (topic_id, source_title, source_url, summary, retrieval_status, retrieved_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    topic_id,
                    reference.source_title,
                    reference.source_url,
                    reference.summary,
                    reference.retrieval_status,
                    now,
                ),
            )
            quiz_id = conn.execute(
                "INSERT INTO quizzes (topic_id, status, grounding_status, generation_error, created_at) VALUES (?, ?, ?, ?, ?)",
                (topic_id, "ready", grounding_status, None, now),
            ).lastrowid
            for question in questions:
                question_id = conn.execute(
                    """
                    INSERT INTO questions (quiz_id, position, prompt, correct_label, explanation)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        quiz_id,
                        question.position,
                        question.prompt,
                        question.correct_label,
                        question.explanation,
                    ),
                ).lastrowid
                for choice in question.choices:
                    conn.execute(
                        "INSERT INTO answer_choices (question_id, label, text) VALUES (?, ?, ?)",
                        (question_id, choice.label, choice.text),
                    )
            return int(quiz_id)

    def get_quiz(self, quiz_id: int) -> Quiz | None:
        with self.connect() as conn:
            quiz_row = conn.execute(
                """
                SELECT q.*, t.text, t.normalized_text, t.validation_status, t.created_at AS topic_created_at
                FROM quizzes q
                JOIN topics t ON t.id = q.topic_id
                WHERE q.id = ?
                """,
                (quiz_id,),
            ).fetchone()
            if quiz_row is None:
                return None
            return self._quiz_from_row(conn, quiz_row)

    def save_attempt(self, quiz: Quiz, answers: list[AttemptAnswer], score: int) -> int:
        if quiz.id is None:
            raise ValueError("Quiz must be persisted before saving an attempt.")
        now = utc_now()
        with self.connect() as conn:
            existing = conn.execute(
                "SELECT id FROM quiz_attempts WHERE quiz_id = ?",
                (quiz.id,),
            ).fetchone()
            if existing:
                return int(existing["id"])
            attempt_id = conn.execute(
                "INSERT INTO quiz_attempts (quiz_id, score, total_questions, submitted_at) VALUES (?, ?, ?, ?)",
                (quiz.id, score, len(quiz.questions), now),
            ).lastrowid
            for answer in answers:
                conn.execute(
                    """
                    INSERT INTO attempt_answers (attempt_id, question_id, selected_label, is_correct)
                    VALUES (?, ?, ?, ?)
                    """,
                    (attempt_id, answer.question_id, answer.selected_label, int(answer.is_correct)),
                )
            conn.execute("UPDATE quizzes SET status = ? WHERE id = ?", ("submitted", quiz.id))
            return int(attempt_id)

    def get_attempt_by_quiz(self, quiz_id: int) -> QuizAttempt | None:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM quiz_attempts WHERE quiz_id = ?", (quiz_id,)).fetchone()
            if row is None:
                return None
            answers = self._attempt_answers(conn, int(row["id"]))
            return QuizAttempt(
                id=int(row["id"]),
                quiz_id=int(row["quiz_id"]),
                score=int(row["score"]),
                total_questions=int(row["total_questions"]),
                submitted_at=row["submitted_at"],
                answers=answers,
            )

    def list_history(self) -> list[QuizHistory]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT a.id AS attempt_id, t.text AS topic_text, a.score, a.total_questions,
                       a.submitted_at, q.grounding_status
                FROM quiz_attempts a
                JOIN quizzes q ON q.id = a.quiz_id
                JOIN topics t ON t.id = q.topic_id
                ORDER BY a.submitted_at DESC, a.id DESC
                """
            ).fetchall()
            return [
                QuizHistory(
                    attempt_id=int(row["attempt_id"]),
                    topic_text=row["topic_text"],
                    score=int(row["score"]),
                    total_questions=int(row["total_questions"]),
                    submitted_at=row["submitted_at"],
                    grounding_status=row["grounding_status"],
                )
                for row in rows
            ]

    def get_review(self, attempt_id: int) -> ReviewSummary | None:
        with self.connect() as conn:
            attempt_row = conn.execute(
                """
                SELECT a.*, q.grounding_status, t.text AS topic_text
                FROM quiz_attempts a
                JOIN quizzes q ON q.id = a.quiz_id
                JOIN topics t ON t.id = q.topic_id
                WHERE a.id = ?
                """,
                (attempt_id,),
            ).fetchone()
            if attempt_row is None:
                return None

            question_rows = conn.execute(
                """
                SELECT qu.*, aa.selected_label, aa.is_correct
                FROM questions qu
                JOIN attempt_answers aa ON aa.question_id = qu.id
                WHERE aa.attempt_id = ?
                ORDER BY qu.position
                """,
                (attempt_id,),
            ).fetchall()
            review_questions = []
            for question_row in question_rows:
                choices = self._choices_for_question(conn, int(question_row["id"]))
                review_questions.append(
                    ReviewQuestion(
                        question_id=int(question_row["id"]),
                        position=int(question_row["position"]),
                        prompt=question_row["prompt"],
                        choices=choices,
                        selected_label=question_row["selected_label"],
                        correct_label=question_row["correct_label"],
                        is_correct=bool(question_row["is_correct"]),
                        explanation=question_row["explanation"],
                    )
                )
            return ReviewSummary(
                quiz_id=int(attempt_row["quiz_id"]),
                attempt_id=int(attempt_row["id"]),
                topic_text=attempt_row["topic_text"],
                score=int(attempt_row["score"]),
                total_questions=int(attempt_row["total_questions"]),
                submitted_at=attempt_row["submitted_at"],
                grounding_status=attempt_row["grounding_status"],
                questions=review_questions,
            )

    def _quiz_from_row(self, conn: sqlite3.Connection, quiz_row: sqlite3.Row) -> Quiz:
        topic = QuizTopic(
            id=int(quiz_row["topic_id"]),
            text=quiz_row["text"],
            normalized_text=quiz_row["normalized_text"],
            validation_status=quiz_row["validation_status"],
            created_at=quiz_row["topic_created_at"],
        )
        references = [
            ReferenceMaterial(
                id=int(row["id"]),
                topic_id=int(row["topic_id"]),
                source_title=row["source_title"],
                source_url=row["source_url"],
                summary=row["summary"],
                retrieval_status=row["retrieval_status"],
                retrieved_at=row["retrieved_at"],
            )
            for row in conn.execute("SELECT * FROM reference_material WHERE topic_id = ?", (topic.id,)).fetchall()
        ]
        question_rows = conn.execute(
            "SELECT * FROM questions WHERE quiz_id = ? ORDER BY position",
            (quiz_row["id"],),
        ).fetchall()
        questions = [
            Question(
                id=int(row["id"]),
                quiz_id=int(row["quiz_id"]),
                position=int(row["position"]),
                prompt=row["prompt"],
                correct_label=row["correct_label"],
                explanation=row["explanation"],
                choices=self._choices_for_question(conn, int(row["id"])),
            )
            for row in question_rows
        ]
        return Quiz(
            id=int(quiz_row["id"]),
            topic=topic,
            status=quiz_row["status"],
            grounding_status=quiz_row["grounding_status"],
            generation_error=quiz_row["generation_error"],
            created_at=quiz_row["created_at"],
            references=references,
            questions=questions,
        )

    def _choices_for_question(self, conn: sqlite3.Connection, question_id: int) -> list[AnswerChoice]:
        rows = conn.execute(
            "SELECT * FROM answer_choices WHERE question_id = ? ORDER BY label",
            (question_id,),
        ).fetchall()
        return [
            AnswerChoice(
                id=int(row["id"]),
                question_id=int(row["question_id"]),
                label=row["label"],
                text=row["text"],
            )
            for row in rows
        ]

    def _attempt_answers(self, conn: sqlite3.Connection, attempt_id: int) -> list[AttemptAnswer]:
        rows = conn.execute(
            "SELECT * FROM attempt_answers WHERE attempt_id = ? ORDER BY question_id",
            (attempt_id,),
        ).fetchall()
        return [
            AttemptAnswer(
                id=int(row["id"]),
                attempt_id=int(row["attempt_id"]),
                question_id=int(row["question_id"]),
                selected_label=row["selected_label"],
                is_correct=bool(row["is_correct"]),
            )
            for row in rows
        ]
