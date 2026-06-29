from __future__ import annotations

import logging
import os
import sys
from pathlib import Path

from flask import Flask

from aiquiz.config import build_config, load_ai_secret
from aiquiz.services.llm_client import OpenAILLMClient
from aiquiz.services.quiz_generator import QuizGenerationService
from aiquiz.services.retrieval import WikipediaRetriever
from aiquiz.storage.repository import Repository
from aiquiz.web.routes import bp


def create_app(
    *,
    database_path: str | Path | None = None,
    repository: Repository | None = None,
    quiz_generator: QuizGenerationService | None = None,
) -> Flask:
    config = build_config(database_path=Path(database_path) if database_path else None)
    app = Flask(__name__)
    app.config["APP_CONFIG"] = config
    app.config["REPOSITORY"] = repository or Repository(config.database_path)
    app.config["QUIZ_GENERATOR"] = quiz_generator or _default_generator(config.secret_key_path)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

    app.config["REPOSITORY"].init_db()
    app.register_blueprint(bp)
    return app


def _default_generator(secret_key_path: Path) -> QuizGenerationService:
    secret = load_ai_secret(secret_key_path)
    return QuizGenerationService(
        retriever=WikipediaRetriever(),
        llm_client=OpenAILLMClient(secret),
    )


def init_db(database_path: str | Path | None = None) -> None:
    config = build_config(database_path=Path(database_path) if database_path else None)
    Repository(config.database_path).init_db()


def main(argv: list[str] | None = None) -> int:
    argv = list(argv or sys.argv[1:])
    if argv and argv[0] == "init-db":
        init_db()
        print("Initialized local quiz storage.")
        return 0

    app = create_app()
    port = int(os.getenv("PORT", "5000"))
    debug = os.getenv("FLASK_DEBUG", "").lower() in {"1", "true", "yes"}
    print(f"Starting AI Quiz Builder at http://127.0.0.1:{port}")
    app.run(host="127.0.0.1", port=port, debug=debug)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
