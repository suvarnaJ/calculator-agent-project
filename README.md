# Calculator API (FastAPI)

A calculator web service built with FastAPI: arithmetic endpoints, a safe
expression evaluator (no `eval`/`exec`), an in-memory calculation history,
and a responsive browser frontend served by the same app.

## Stack

- Python 3.9+
- FastAPI + Pydantic v2
- Uvicorn
- Pytest + HTTPX (TestClient)

## Project structure

```
calculator-agent-project/
├── app/
│   ├── __init__.py
│   ├── main.py          # FastAPI routes, models, error handlers
│   ├── calculator.py    # Pure math logic + safe expression parser
│   ├── history.py       # Thread-safe in-memory history (last 20)
│   └── static/
│       ├── index.html
│       ├── style.css
│       └── script.js
├── tests/
│   ├── test_api.py
│   └── test_calculator.py
├── requirements.txt
├── Dockerfile
├── .dockerignore
├── README.md
└── prompts.md
```

## Installation

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate

pip install -r requirements.txt
```

## Run the application

```bash
uvicorn app.main:app --reload
```

The API is at `http://127.0.0.1:8000` and the calculator UI at
`http://127.0.0.1:8000/`. Interactive API docs: `http://127.0.0.1:8000/docs`.

## API documentation

| Method | Path        | Body                          | Description |
|--------|-------------|-------------------------------|-------------|
| GET    | `/health`   | –                             | Health status |
| POST   | `/add`      | `{"a": 2, "b": 3}`            | Sum |
| POST   | `/subtract` | `{"a": 2, "b": 3}`            | Difference |
| POST   | `/multiply` | `{"a": 2, "b": 3}`            | Product |
| POST   | `/divide`   | `{"a": 2, "b": 3}`            | Quotient (400 on zero divisor) |
| POST   | `/power`    | `{"a": 2, "b": 3}`            | `a` raised to `b` |
| POST   | `/calculate`| `{"expression": "2 + 3 * 4"}` | Safe expression evaluation |
| GET    | `/history`  | –                             | Last 20 successful calculations, newest first |

Examples:

```bash
curl http://localhost:8000/health
curl -X POST http://localhost:8000/add -H "Content-Type: application/json" -d '{"a": 2, "b": 3}'
curl -X POST http://localhost:8000/calculate -H "Content-Type: application/json" -d '{"expression": "(2 + 3) * 4"}'
curl http://localhost:8000/history
```

### Behaviour notes

- Request bodies use **strict Pydantic models**: numeric strings (`"2"`),
  booleans and nulls are rejected with HTTP 422.
- Division by zero returns **HTTP 400** with a clear message.
- `/calculate` supports `+ - * / **` (right-associative) and parentheses,
  decimals and negative numbers. Anything else (unknown operators,
  malformed syntax) is rejected with HTTP 400. Parsing is a hand-written
  tokenizer + recursive-descent parser; `eval()`/`exec()` are never used.
- Only **successful** calculations are recorded in history (in-memory,
  per-process, capped at 20 entries, newest first).

## Testing

```bash
pytest -v
```

Tests cover: normal calculations, negative and decimal numbers, division
by zero, invalid input, invalid expressions, operator precedence,
parentheses and the 20-record history limit.

## Docker

```bash
docker build -t calculator-api .
docker run -p 8000:8000 calculator-api
```

Then open `http://localhost:8000/`.