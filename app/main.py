"""FastAPI application: calculator endpoints, history and frontend."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from app.calculator import (
    DivisionByZeroError,
    ExpressionError,
    add,
    divide,
    evaluate_expression,
    multiply,
    power,
    subtract,
)
from app.history import history_store

app = FastAPI(title="Calculator API", version="1.0.0")

STATIC_DIR = Path(__file__).parent / "static"


# ---------------------------------------------------------------------------
# Request models (strict: numeric strings and booleans are rejected)
# ---------------------------------------------------------------------------


class TwoOperandRequest(BaseModel):
    """Body for binary operations: two numeric values ``a`` and ``b``."""

    model_config = ConfigDict(strict=True)

    a: float = Field(..., description="First operand")
    b: float = Field(..., description="Second operand")


class ExpressionRequest(BaseModel):
    """Body for /calculate: an arithmetic expression string."""

    model_config = ConfigDict(strict=True)

    expression: str = Field(..., description="Arithmetic expression")


class CalculationResult(BaseModel):
    """Result of a successful calculation."""

    result: float


class HistoryEntry(BaseModel):
    """One recorded calculation."""

    operation: str
    expression: str
    result: float
    timestamp: str


# ---------------------------------------------------------------------------
# Error handling
# ---------------------------------------------------------------------------


@app.exception_handler(DivisionByZeroError)
async def division_by_zero_handler(request: Request, exc: DivisionByZeroError) -> JSONResponse:
    """Return HTTP 400 for division by zero."""
    return JSONResponse(status_code=400, content={"detail": str(exc)})


@app.exception_handler(ExpressionError)
async def expression_error_handler(request: Request, exc: ExpressionError) -> JSONResponse:
    """Return HTTP 400 for invalid expressions."""
    return JSONResponse(status_code=400, content={"detail": str(exc)})


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _format_number(value: float) -> str:
    """Format a float for display: ``3.0`` becomes ``3``."""
    return str(int(value)) if value == int(value) else str(value)


def _compute(operation: str, a: float, b: float, func) -> Dict[str, Any]:
    """Run a binary operation, record it and return the result payload."""
    result = func(a, b)
    history_store.add(
        operation,
        f"{_format_number(a)} {operation} {_format_number(b)}",
        result,
    )
    return {"result": result}


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@app.get("/health")
def health() -> Dict[str, str]:
    """Return application health status."""
    return {"status": "ok"}


@app.post("/add")
def add_endpoint(body: TwoOperandRequest) -> Dict[str, Any]:
    """Add two numbers."""
    return _compute("add", body.a, body.b, add)


@app.post("/subtract")
def subtract_endpoint(body: TwoOperandRequest) -> Dict[str, Any]:
    """Subtract the second number from the first."""
    return _compute("subtract", body.a, body.b, subtract)


@app.post("/multiply")
def multiply_endpoint(body: TwoOperandRequest) -> Dict[str, Any]:
    """Multiply two numbers."""
    return _compute("multiply", body.a, body.b, multiply)


@app.post("/divide")
def divide_endpoint(body: TwoOperandRequest) -> Dict[str, Any]:
    """Divide the first number by the second (400 on zero divisor)."""
    return _compute("divide", body.a, body.b, divide)


@app.post("/power")
def power_endpoint(body: TwoOperandRequest) -> Dict[str, Any]:
    """Raise the first number to the power of the second."""
    return _compute("power", body.a, body.b, power)


@app.post("/calculate")
def calculate_endpoint(body: ExpressionRequest) -> Dict[str, Any]:
    """Safely evaluate an arithmetic expression string."""
    result = evaluate_expression(body.expression)
    history_store.add("calculate", body.expression, result)
    return {"result": result}


@app.get("/history")
def get_history() -> Dict[str, Any]:
    """Return the last 20 successful calculations, newest first."""
    return {"history": history_store.list()}


# ---------------------------------------------------------------------------
# Frontend
# ---------------------------------------------------------------------------


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    """Serve the calculator web interface."""
    return FileResponse(STATIC_DIR / "index.html")


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")