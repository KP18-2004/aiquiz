from __future__ import annotations

from flask import Blueprint, current_app, redirect, render_template, request, url_for

from aiquiz.config import UserSafeError
from aiquiz.services.scoring import ScoringError, score_answers
from aiquiz.web.forms import collect_answers, validate_topic


bp = Blueprint("web", __name__)


def repository():
    return current_app.config["REPOSITORY"]


def quiz_generator():
    return current_app.config["QUIZ_GENERATOR"]


@bp.get("/")
def index():
    return render_template("index.html")


@bp.post("/quizzes")
def create_quiz():
    valid, normalized_topic, message = validate_topic(request.form.get("topic"))
    if not valid:
        return render_template("index.html", error=message, topic=normalized_topic), 400

    try:
        generated = quiz_generator().generate(normalized_topic)
        quiz_id = repository().create_quiz(
            topic_text=normalized_topic,
            normalized_topic=normalized_topic,
            reference=generated.reference,
            questions=generated.questions,
            grounding_status=generated.grounding_status,
        )
        return redirect(url_for("web.show_quiz", quiz_id=quiz_id))
    except UserSafeError as exc:
        current_app.logger.warning("Quiz generation failed with user-safe error: %s", exc, exc_info=True)
        return render_template("index.html", error=str(exc), topic=normalized_topic), 400
    except Exception:
        current_app.logger.exception("Unexpected quiz generation failure for topic %r", normalized_topic)
        return render_template(
            "index.html",
            error="Quiz generation failed. Please try again.",
            topic=normalized_topic,
        ), 500


@bp.get("/quizzes/<int:quiz_id>")
def show_quiz(quiz_id: int):
    quiz = repository().get_quiz(quiz_id)
    if quiz is None:
        return render_template("index.html", error="Quiz not found."), 404
    existing_attempt = repository().get_attempt_by_quiz(quiz_id)
    if existing_attempt and existing_attempt.id:
        return redirect(url_for("web.show_history_detail", attempt_id=existing_attempt.id))
    return render_template("quiz.html", quiz=quiz, missing=[])


@bp.post("/quizzes/<int:quiz_id>/submit")
def submit_quiz(quiz_id: int):
    quiz = repository().get_quiz(quiz_id)
    if quiz is None:
        return render_template("index.html", error="Quiz not found."), 404

    question_ids = [question.id for question in quiz.questions if question.id is not None]
    answers, missing = collect_answers(request.form, question_ids)
    if missing:
        return render_template(
            "quiz.html",
            quiz=quiz,
            missing=missing,
            error="Answer every question before submitting.",
        ), 400

    try:
        score, attempt_answers = score_answers(quiz.questions, answers)
        attempt_id = repository().save_attempt(quiz, attempt_answers, score)
        return redirect(url_for("web.show_history_detail", attempt_id=attempt_id))
    except ScoringError as exc:
        return render_template("quiz.html", quiz=quiz, missing=[], error=str(exc)), 400


@bp.get("/history")
def history():
    attempts = repository().list_history()
    return render_template("history.html", attempts=attempts)


@bp.get("/history/<int:attempt_id>")
def show_history_detail(attempt_id: int):
    review = repository().get_review(attempt_id)
    if review is None:
        return render_template("history.html", attempts=repository().list_history(), error="Attempt not found."), 404
    return render_template("results.html", review=review)
