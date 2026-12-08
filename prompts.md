# Prompts Log

Prompts used to build this project, in execution order, and what each produced.

## 1. Build the calculator API project

> Act as a senior Python backend developer. First analyse the requirements
> and propose an implementation plan. Do not start coding until the plan is
> clear. […] Build a Calculator API using FastAPI with endpoints /health,
> /add, /subtract, /multiply, /divide, /power, /calculate (safe expression
> parser, no eval), /history (last 20, newest first), Pydantic validation,
> 400 for division by zero, pytest + TestClient tests, a responsive
> frontend served at /, README.md, prompts.md, Dockerfile, and verification
> by actually running the tests and server.

**Produced:** implementation plan, full project structure (`app/`, `tests/`,
static frontend), FastAPI application with strict Pydantic models and custom
error handlers, safe tokenizer + recursive-descent expression parser,
thread-safe 20-entry history store, ~90 pytest tests, README.md, Dockerfile,
.dockerignore, requirements.txt, and verification results (pytest run and
live server check).