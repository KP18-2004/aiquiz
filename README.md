# AI Quiz Builder

AI Quiz Builder is a small web MVP that generates five-question multiple-choice quizzes from a user-provided topic. It retrieves public reference context, asks an OpenAI-compatible model to produce structured quiz content, lets the user submit answers, scores the result, stores the attempt, and supports past quiz review.

## Architecture

The app is a single Python/Flask project under `src/aiquiz`.

- `src/aiquiz/web/routes.py`: browser routes for topic entry, quiz display, submission, results, and history
- `src/aiquiz/services/retrieval.py`: public reference retrieval for topic grounding
- `src/aiquiz/services/llm_client.py`: OpenAI-compatible AI client adapter
- `src/aiquiz/services/quiz_generator.py`: generation orchestration and structure validation
- `src/aiquiz/services/scoring.py`: answer validation and scoring
- `src/aiquiz/storage/repository.py`: SQLite persistence and review queries
- `src/aiquiz/templates/`: server-rendered pages

This structure keeps the prototype easy to run while separating the main responsibilities for review and testing.

## Requirements

- Python 3.11 or newer
- Internet access for Wikipedia retrieval and AI generation
- A valid OpenAI-compatible API key saved locally in `secret_key.txt`

The project includes dependency files:

- `requirements.txt`: standard Python dependency file
- `requirement.txt`: duplicate compatibility file for reviewers who expect the singular filename

## Setup, Build, And Start

Run all commands from the project root:

```powershell
cd C:\aiquiz
```

### 1. Create and activate a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
```

### 2. Install dependencies

Use the standard dependency file:

```powershell
python -m pip install -r requirements.txt
```

If a reviewer specifically asks for `requirement.txt`, this equivalent command also works:

```powershell
python -m pip install -r requirement.txt
```

### 3. Install the app package locally

This project uses a `src/` layout, so install it in editable mode:

```powershell
python -m pip install -e .
```

### 4. Add the AI key

Create `secret_key.txt` in the project root:

```powershell
Set-Content -Path secret_key.txt -Value "your_api_key_here"
```

`secret_key.txt` is required at runtime and must not be committed.

### 5. Initialize the database

SQLite storage is created locally:

```powershell
python -m aiquiz.app init-db
```

### 6. Start the application

```powershell
python -m aiquiz.app
```

Open `http://127.0.0.1:5000`.

To run on a different port:

```powershell
$env:PORT = "5001"
python -m aiquiz.app
```

To stop the app, press `Ctrl+C` in the terminal running the server.

## Test The Application

Run the automated tests:

```powershell
python -m pytest
```

Expected result:

```text
25 passed
```

## AI and retrieval

The app treats `secret_key.txt` as the canonical local credential source. The LLM adapter uses the OpenAI Python client and asks for a strict JSON response with exactly five questions, four choices, one correct answer, and an explanation for every question.

Before generation, the retrieval service looks up public topic context from Wikipedia. If useful reference material is found, the quiz is marked `grounded`. If retrieval is unavailable, the quiz flow can continue with an `ungrounded` status so reviewers can see the limitation clearly.

## Persistence

SQLite stores topics, reference material, quizzes, questions, answer choices, submitted attempts, selected answers, scores, explanations, and grounding status. Past attempts are available through the history page.

The tests cover configuration safety, retrieval behavior, generated quiz validation, scoring, persistence, route contracts, README content, and a browser-flow smoke test through Flask's test client.

## Validation scenarios

- Generate a quiz for `Photosynthesis` and confirm five questions appear.
- Submit answers and confirm the score is shown as `X/5 correct`.
- Complete two quizzes and confirm both appear in history.
- Temporarily remove `secret_key.txt` and confirm the app shows a safe configuration error.

## Tradeoffs

- Server-rendered Flask pages keep the MVP small and interview-friendly.
- SQLite is enough for local persistence but does not provide cross-device sync.
- Wikipedia retrieval is simple and transparent, but it is not a full retrieval-augmented search pipeline.
- The AI provider is isolated behind an adapter so a different provider can be added without changing route or scoring code.
- UI polish is intentionally modest; correctness, modularity, and demonstrability are prioritized.
