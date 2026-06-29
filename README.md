# AI Quiz Builder

AI Quiz Builder is a small web MVP that generates five-question multiple-choice quizzes from a user-provided topic. It retrieves public reference context, asks an OpenAI-compatible model to produce structured quiz content, lets the user submit answers, scores the result, stores the attempt, and supports past quiz review.

---

## 1. Architecture

### 1.1 High-Level Overview

The application follows a **layered architecture** with clear separation of concerns across four layers:

```
┌─────────────────────────────────────────────────────┐
│                   Presentation Layer                │
│          (Flask routes, Jinja2 templates, CSS)      │
├─────────────────────────────────────────────────────┤
│                   Application Layer                 │
│       (QuizGenerationService, ScoringService)       │
├──────────────────────┬──────────────────────────────┤
│   External Services  │      Data Access Layer       │
│  (WikipediaRetriever │      (Repository, SQLite)    │
│   OpenAILLMClient)   │                              │
└──────────────────────┴──────────────────────────────┘
```

### 1.2 Project Structure

```
src/aiquiz/
├── app.py                      # Application factory, CLI entry point
├── config.py                   # Configuration, secret loading, error types
├── models.py                   # Domain dataclasses (Quiz, Question, Attempt, etc.)
├── services/
│   ├── retrieval.py            # Wikipedia API retrieval for topic grounding
│   ├── llm_client.py           # OpenAI-compatible LLM adapter
│   ├── quiz_generator.py       # Orchestrates retrieval → LLM → validation
│   └── scoring.py              # Answer comparison and score calculation
├── storage/
│   ├── schema.sql              # SQLite DDL (7 tables)
│   └── repository.py           # All database read/write operations
├── web/
│   ├── routes.py               # Flask Blueprint with 6 route handlers
│   └── forms.py                # Topic validation and form answer collection
├── templates/
│   ├── index.html              # Topic entry page
│   ├── quiz.html               # Quiz display with radio-button choices
│   ├── results.html            # Score + per-question review
│   └── history.html            # Past quiz attempts list
└── static/
    └── styles.css              # Application styles
```

### 1.3 Component Diagram

```
                        ┌──────────────┐
                        │   Browser    │
                        └──────┬───────┘
                               │ HTTP
                        ┌──────▼───────┐
                        │  Flask App   │
                        │  (routes.py) │
                        └──┬───┬───┬───┘
                           │   │   │
              ┌────────────┘   │   └─────────────┐
              │                │                 │
     ┌────────▼──────┐  ┌─────▼──────┐  ┌───────▼──────┐
     │  QuizGenera-  │  │  Scoring   │  │  Repository  │
     │  tionService  │  │  Service   │  │  (SQLite)    │
     └───┬───────┬───┘  └────────────┘  └──────────────┘
         │       │
  ┌──────▼──┐ ┌──▼──────────┐
  │Wikipedia│ │ OpenAI LLM  │
  │Retriever│ │   Client    │
  └─────────┘ └──────┬──────┘
                     │ HTTPS
              ┌──────▼──────┐
              │ OpenAI API  │
              └─────────────┘
```

---

## 2. User Journey

### 2.1 Flow Summary

| Step | User Action | System Response |
|------|-------------|-----------------|
| 1 | Opens app at `http://127.0.0.1:5000` | Renders topic entry form (`index.html`) |
| 2 | Types a topic (e.g. "Photosynthesis") and clicks **Generate quiz** | Validates topic → Retrieves Wikipedia context → Sends prompt to LLM → Validates 5-question JSON → Persists quiz to SQLite |
| 3 | Sees the generated quiz with 5 MCQ questions | Renders `quiz.html` with radio buttons per question |
| 4 | Selects answers for all 5 questions and clicks **Submit quiz** | Collects answers → Scores against correct labels → Saves attempt → Redirects to results |
| 5 | Views score and per-question review | Renders `results.html` with score, selected vs correct answer, and explanations |
| 6 | Clicks **Past quizzes** in the navigation bar | Queries all past attempts → Renders `history.html` |
| 7 | Clicks a past attempt | Loads full review from DB → Renders `results.html` |

### 2.2 Journey Snapshots

The first screen asks for a topic and starts quiz generation.

![Generate a knowledge quiz screen](docs/images/user-journey-generate-quiz.png)

After submission, the saved review page shows the score, selected answers, correct answers, and explanations.

![Quiz results review screen](docs/images/user-journey-results-review.png)

### 2.3 User Journey Diagram

```
  [User]                                          [System]
    │                                                │
    │──── Opens http://127.0.0.1:5000 ──────────────►│
    │◄─── Renders topic entry form ──────────────────│
    │                                                │
    │──── Submits topic "Photosynthesis" ───────────►│
    │          │                                     │
    │          │    ┌──── Wikipedia API ────┐        │
    │          │    │  Fetch topic summary  │        │
    │          │    └──────────┬────────────┘        │
    │          │    ┌──────────▼────────────┐        │
    │          │    │    OpenAI API call    │        │
    │          │    │  Generate 5 questions │        │
    │          │    └──────────┬────────────┘        │
    │          │    ┌──────────▼────────────┐        │
    │          │    │  Validate + Persist   │        │
    │          │    └──────────┬────────────┘        │
    │◄─── Redirect to quiz page ─────────────────────│
    │                                                │
    │──── Selects answers, clicks Submit ───────────►│
    │          │    ┌──────────▼────────────┐        │
    │          │    │  Score + Save attempt │        │
    │          │    └──────────┬────────────┘        │
    │◄─── Redirect to results page ──────────────────│
    │                                                │
    │──── Clicks "Past quizzes" ────────────────────►│
    │◄─── Renders history list ──────────────────────│
```

---

## 3. Sequence Diagram

### 3.1 Quiz Generation Sequence

```
Browser          routes.py      QuizGenerationService   WikipediaRetriever   OpenAILLMClient    Repository
  │                 │                   │                       │                  │                │
  │─POST /quizzes──►│                   │                       │                  │                │
  │                 │──validate_topic()─►│                      │                  │                │
  │                 │◄─(ok, topic)──────│                       │                  │                │
  │                 │──generate(topic)──►│                      │                  │                │
  │                 │                   │──retrieve(topic)─────►│                  │                │
  │                 │                   │                       │──GET opensearch─►│(Wikipedia API) │
  │                 │                   │                       │◄─search results──│                │
  │                 │                   │                       │──GET summary────►│                │
  │                 │                   │◄─RetrievalResult──────│                  │                │
  │                 │                   │──generate_questions()─────────────────►  │                │
  │                 │                   │                                          │──POST /chat───►│(OpenAI API)
  │                 │                   │                                          │◄─JSON response─│
  │                 │                   │◄─list[dict] (5 questions)──────────────  │                │
  │                 │                   │──validate_generated_questions()          │                │
  │                 │◄─GeneratedQuiz────│                       │                  │                │
  │                 │──create_quiz()───────────────────────────────────────────────────────────────►│
  │                 │◄─quiz_id──────────────────────────────────────────────────────────────────────│
  │◄─302 redirect──│                   │                        │                  │                │
```

### 3.2 Quiz Submission Sequence

```
Browser          routes.py       ScoringService       Repository
  │                 │                  │                │
  │─POST /submit───►│                  │                │
  │                 │──get_quiz()──────────────────────►│
  │                 │◄─Quiz object───────────────────── │
  │                 │──collect_answers()                │
  │                 │──score_answers()─►│               │
  │                 │                  │─compare labels─│
  │                 │◄─(score, answers)│                │
  │                 │──save_attempt()──────────────────►│
  │                 │◄─attempt_id───────────────────────│
  │◄─302 redirect──│                  │                 │
```

---

## 4. Entry Points In Various Components

### 4.1 Application Entry Point

| Entry Point | File | Function | Purpose |
|-------------|------|----------|---------|
| CLI / Server start | `app.py` | `main()` | Parses `sys.argv`; runs `init-db` or starts Flask server |
| App factory | `app.py` | `create_app()` | Builds the Flask app, wires all dependencies, registers blueprint |
| DB initialization | `app.py` | `init_db()` | Creates SQLite tables from `schema.sql` |

### 4.2 Web Layer Entry Points (Flask Routes)

| HTTP Method | URL Pattern | Handler Function | Template |
|-------------|-------------|-------------------|----------|
| `GET` | `/` | `index()` | `index.html` |
| `POST` | `/quizzes` | `create_quiz()` | redirects or `index.html` on error |
| `GET` | `/quizzes/<quiz_id>` | `show_quiz()` | `quiz.html` |
| `POST` | `/quizzes/<quiz_id>/submit` | `submit_quiz()` | redirects or `quiz.html` on error |
| `GET` | `/history` | `history()` | `history.html` |
| `GET` | `/history/<attempt_id>` | `show_history_detail()` | `results.html` |

### 4.3 Service Layer Entry Points

| Service | File | Key Method | Input → Output |
|---------|------|------------|----------------|
| **QuizGenerationService** | `quiz_generator.py` | `generate(topic)` | `str` → `GeneratedQuiz` |
| **WikipediaRetriever** | `retrieval.py` | `retrieve(topic)` | `str` → `RetrievalResult` |
| **OpenAILLMClient** | `llm_client.py` | `generate_questions(topic, summary, status)` | `(str, str, str)` → `list[dict]` |
| **Scoring** | `scoring.py` | `score_answers(questions, selected)` | `(list[Question], dict)` → `(int, list[AttemptAnswer])` |

### 4.4 Storage Layer Entry Points

| Method | Purpose |
|--------|---------|
| `Repository.init_db()` | Execute `schema.sql` to create all tables |
| `Repository.create_quiz()` | Insert topic, reference, quiz, questions, and choices |
| `Repository.get_quiz()` | Load a full quiz with nested questions and choices |
| `Repository.save_attempt()` | Persist user answers and score |
| `Repository.list_history()` | List all past quiz attempts |
| `Repository.get_review()` | Load full review detail for a specific attempt |

### 4.5 Form Helpers Entry Points

| Function | File | Purpose |
|----------|------|---------|
| `validate_topic()` | `forms.py` | Normalize and validate topic input (min 3 chars) |
| `collect_answers()` | `forms.py` | Extract and validate `q_<id>` radio selections from POST form |

---

## 5. AI and retrieval

### 5.1 Interaction Flow

```
┌──────────────────┐      ┌───────────────────┐      ┌─────────────────┐
│  QuizGeneration  │      │  OpenAILLMClient  │      │   OpenAI API    │
│     Service      │      │                   │      │  (gpt-4o-mini)  │
└────────┬─────────┘      └────────┬──────────┘      └────────┬────────┘
         │                         │                          │
         │─generate_questions()───►│                          │
         │  (topic, summary,       │                          │
         │   grounding_status)     │                          │
         │                         │─_build_prompt()          │
         │                         │  (constructs user msg)   │
         │                         │                          │
         │                         │─chat.completions.create()│
         │                         │  model: gpt-4o-mini      │
         │                         │  temperature: 0.4        │
         │                         │  system: "Return only    │
         │                         │   valid JSON"            │
         │                         │  user: <prompt>     ────►│
         │                         │                          │
         │                         │◄──── JSON response ──────│
         │                         │                          │
         │                         │─json.loads(response)     │
         │                         │─extract "questions" key  │
         │◄─list[dict]────────────│                           │
         │                         │                          │
         │─validate_generated_     │                          │
         │  questions()            │                          │
         │  (5 questions, 4        │                          │
         │   choices each,         │                          │
         │   correct_label,        │                          │
         │   explanation)          │                          │
```

### 5.2 LLM Request Structure

- **Model**: `gpt-4o-mini` (configurable via constructor)
- **Temperature**: `0.4` (low randomness for factual quiz content)
- **Messages**: Two-message conversation:
  - **System message**: `"Return only valid JSON. No markdown fences."`
  - **User message**: The constructed prompt (see Section 7.2)

### 5.3 Expected LLM Response Format

```json
{
  "questions": [
    {
      "prompt": "What is the primary pigment in photosynthesis?",
      "choices": {"A": "Chlorophyll", "B": "Melanin", "C": "Hemoglobin", "D": "Carotene"},
      "correct_label": "A",
      "explanation": "Chlorophyll is the green pigment that captures light energy."
    }
  ]
}
```

### 5.4 Validation Rules (post-LLM)

Performed by `validate_generated_questions()` in `quiz_generator.py`:

- Exactly **5 questions** in the response
- Each question has a non-empty **prompt**
- Each question has exactly **4 choices** (A, B, C, D)
- **correct_label** is one of A/B/C/D
- Non-empty **explanation** for every question
- No **duplicate** choice text within a question

### 5.5 Error Handling

| Error Type | HTTP Status | User-Facing Message |
|------------|-------------|---------------------|
| `RateLimitError` (429) | 400 | "AI service rate limit or quota was reached..." |
| `AuthenticationError` (401) | 400 | "AI credential was rejected..." |
| Validation failure | 400 | "AI response did not contain exactly five questions." |
| Any other LLM error | 400 | "AI quiz generation failed. Please try again." |

---

## 6. Technology Stack

| Layer | Technology | Version | Purpose |
|-------|-----------|---------|---------|
| **Language** | Python | ≥ 3.11 | Core runtime |
| **Web Framework** | Flask | ≥ 3.0 | HTTP routing, request handling, templating |
| **Templating** | Jinja2 | (bundled with Flask) | Server-side HTML rendering |
| **LLM Client** | openai (Python SDK) | ≥ 1.0 | OpenAI API communication |
| **HTTP Client** | requests | ≥ 2.31 | Wikipedia API calls |
| **Database** | SQLite3 | (Python stdlib) | Local persistence (7 tables) |
| **Testing** | pytest | ≥ 8.0 | Unit, integration, and contract tests |
| **HTML Parsing** | beautifulsoup4 | ≥ 4.12 | Test assertions on rendered HTML |
| **Build System** | setuptools | ≥ 68 | Package build with `src/` layout |
| **Styling** | Custom CSS | — | `static/styles.css` |

### 6.1 Database Schema (7 Tables)

```
topics ──1───M── reference_material
  │
  1
  │
  M
quizzes ──1───M── questions ──1───M── answer_choices
  │
  1
  │
  M
quiz_attempts ──1───M── attempt_answers
```

| Table | Purpose |
|-------|---------|
| `topics` | Stores user-entered topics with normalization |
| `reference_material` | Wikipedia retrieval results linked to a topic |
| `quizzes` | Quiz metadata (status, grounding status, timestamps) |
| `questions` | Individual questions with prompt, correct label, explanation |
| `answer_choices` | Four choices (A–D) per question |
| `quiz_attempts` | Submitted attempt with score |
| `attempt_answers` | Per-question user selections with correctness flag |

---

## 7. Secret API Key Usage and Prompt Creation

### 7.1 Secret Key Lifecycle

```
┌─────────────────┐     ┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│  secret_key.txt │────►│  config.py   │────►│   app.py     │────►│ llm_client.py│
│  (project root) │     │load_ai_secret│     │_default_gen()│     │ OpenAILLM-   │
│                 │     │              │     │              │     │ Client(key)  │
└─────────────────┘     └──────────────┘     └──────────────┘     └──────────────┘
```

**Step-by-step:**

1. **File storage**: The API key is stored in `secret_key.txt` in the project root. This file is listed in `.gitignore` and must never be committed.

2. **Loading** (`config.py` → `load_ai_secret()`):
   - Reads `secret_key.txt` as UTF-8 text
   - Strips whitespace
   - Raises `ConfigurationError` if the file is missing, unreadable, or empty
   - Returns the raw key string

3. **Wiring** (`app.py` → `_default_generator()`):
   - Calls `load_ai_secret(secret_key_path)` to get the key
   - Passes it to `OpenAILLMClient(secret)` constructor
   - The client validates the key is non-empty and stores it as `self.api_key`

4. **Usage** (`llm_client.py` → `generate_questions()`):
   - Creates an `OpenAI(api_key=self.api_key)` client instance per call
   - The key is sent over HTTPS in the `Authorization` header by the OpenAI SDK
   - The key is **never logged, rendered in templates, or exposed in error messages**

### 7.2 Prompt Construction

The prompt is built by `OpenAILLMClient._build_prompt()` and is a static method that takes three inputs:

| Parameter | Source | Example |
|-----------|--------|---------|
| `topic` | User form input | `"Photosynthesis"` |
| `reference_summary` | Wikipedia retrieval extract | `"Photosynthesis is a process used by plants..."` |
| `grounding_status` | Retrieval outcome | `"grounded"` or `"ungrounded"` |

**Constructed prompt template:**

```
Create a short knowledge quiz.
Topic: {topic}
Grounding status: {grounding_status}
Reference material: {reference_summary or fallback}

Return JSON with exactly this shape:
{
  "questions": [
    {
      "prompt": "question text",
      "choices": {"A": "choice", "B": "choice", "C": "choice", "D": "choice"},
      "correct_label": "A",
      "explanation": "one or two sentence explanation"
    }
  ]
}
Rules: exactly 5 questions; exactly 4 choices per question; one correct label; explanations required.
```

If no reference material is available, the fallback text is:
`"No reference material was available; mark content as ungrounded."`

### 7.3 Security Considerations

- **No hardcoded keys**: The API key is always read from a local file at runtime
- **Gitignored**: `secret_key.txt` is excluded from version control
- **User-safe errors**: Authentication failures produce generic messages without leaking the key
- **No logging of secrets**: The key value is never written to logs or rendered in HTML

---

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
