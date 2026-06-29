from __future__ import annotations

import json
from typing import Any

from aiquiz.config import ConfigurationError, UserSafeError


class LLMGenerationError(UserSafeError):
    pass


class OpenAILLMClient:
    def __init__(self, api_key: str, model: str = "gpt-4o-mini") -> None:
        if not api_key.strip():
            raise ConfigurationError("AI credential file secret_key.txt is empty.")
        self.api_key = api_key.strip()
        self.model = model

    def generate_questions(self, topic: str, reference_summary: str, grounding_status: str) -> list[dict[str, Any]]:
        try:
            from openai import OpenAI
        except ImportError as exc:
            raise LLMGenerationError("OpenAI client dependency is not installed.") from exc

        prompt = self._build_prompt(topic, reference_summary, grounding_status)
        try:
            client = OpenAI(api_key=self.api_key)
            response = client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "Return only valid JSON. No markdown fences.",
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.4,
            )
            content = response.choices[0].message.content or ""
            data = json.loads(content)
            questions = data.get("questions")
            if not isinstance(questions, list):
                raise ValueError("JSON does not contain questions list.")
            return questions
        except Exception as exc:
            status_code = getattr(exc, "status_code", None)
            exc_name = exc.__class__.__name__
            if status_code == 429 or exc_name == "RateLimitError":
                raise LLMGenerationError(
                    "AI service rate limit or quota was reached. Please wait, check billing/quota, or use another key."
                ) from exc
            if status_code == 401 or exc_name == "AuthenticationError":
                raise LLMGenerationError(
                    "AI credential was rejected. Check secret_key.txt and try again."
                ) from exc
            raise LLMGenerationError("AI quiz generation failed. Please try again.") from exc

    @staticmethod
    def _build_prompt(topic: str, reference_summary: str, grounding_status: str) -> str:
        reference = reference_summary or "No reference material was available; mark content as ungrounded."
        return (
            "Create a short knowledge quiz.\n"
            f"Topic: {topic}\n"
            f"Grounding status: {grounding_status}\n"
            f"Reference material: {reference}\n\n"
            "Return JSON with exactly this shape:\n"
            "{\n"
            '  "questions": [\n'
            "    {\n"
            '      "prompt": "question text",\n'
            '      "choices": {"A": "choice", "B": "choice", "C": "choice", "D": "choice"},\n'
            '      "correct_label": "A",\n'
            '      "explanation": "one or two sentence explanation"\n'
            "    }\n"
            "  ]\n"
            "}\n"
            "Rules: exactly 5 questions; exactly 4 choices per question; one correct label; explanations required."
        )
