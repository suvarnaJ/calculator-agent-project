"""Core calculator logic.

Pure business logic (no FastAPI imports) plus a safe recursive-descent
expression parser. Never uses eval() or exec().
"""

from __future__ import annotations

import math
import re
from typing import List, Tuple, Union

Number = Union[int, float]


class CalculatorError(Exception):
    """Base class for calculator errors."""


class DivisionByZeroError(CalculatorError):
    """Raised when a division by zero is attempted."""


class ExpressionError(CalculatorError):
    """Raised when an expression cannot be parsed or evaluated."""


def add(a: Number, b: Number) -> Number:
    """Return the sum of ``a`` and ``b``."""
    return a + b


def subtract(a: Number, b: Number) -> Number:
    """Return ``a`` minus ``b``."""
    return a - b


def multiply(a: Number, b: Number) -> Number:
    """Return the product of ``a`` and ``b``."""
    return a * b


def divide(a: Number, b: Number) -> Number:
    """Return ``a`` divided by ``b``.

    Raises:
        DivisionByZeroError: if ``b`` is zero.
    """
    if b == 0:
        raise DivisionByZeroError("Division by zero is not allowed")
    return a / b


def power(base: Number, exponent: Number) -> Number:
    """Return ``base`` raised to ``exponent``."""
    try:
        result = base ** exponent
    except (OverflowError, ZeroDivisionError) as exc:
        raise ExpressionError("Power operation failed: " + str(exc)) from exc
    if isinstance(result, complex) or (isinstance(result, float) and math.isinf(result)):
        raise ExpressionError("Power operation overflowed")
    return result


# ---------------------------------------------------------------------------
# Safe expression parser (tokenizer + recursive descent). Grammar:
#   expression := term (("+" | "-") term)*
#   term       := factor (("*" | "/") factor)*
#   factor     := ("+" | "-") factor | atom ("**" factor)?   # right-assoc
#   atom       := NUMBER | "(" expression ")"
# ---------------------------------------------------------------------------

_TOKEN_PATTERN = re.compile(r"(\s+)|(\d+\.\d+|\.\d+|\d+)|(\*\*)|([()+\-*/])|(.)")


def tokenize(expression: str) -> List[Tuple[str, str]]:
    """Split ``expression`` into ``(kind, text)`` tokens.

    Kinds are ``NUMBER``, ``OP``, ``LPAREN`` and ``RPAREN``. Raises
    ExpressionError on unknown characters or empty input.
    """
    if not expression or not expression.strip():
        raise ExpressionError("Expression is empty")

    tokens: List[Tuple[str, str]] = []
    pos = 0
    text = expression.strip()
    while pos < len(text):
        match = _TOKEN_PATTERN.match(text, pos)
        if match is None:  # pragma: no cover - pattern matches everything
            raise ExpressionError("Cannot parse expression at position %d" % pos)
        pos = match.end()
        whitespace, number, power_op, single_op, unknown = match.groups()
        if whitespace is not None:
            continue
        if number is not None:
            tokens.append(("NUMBER", number))
        elif power_op is not None:
            tokens.append(("OP", "**"))
        elif single_op is not None:
            tokens.append(("LPAREN", "(") if single_op == "(" else
                          ("RPAREN", ")") if single_op == ")" else ("OP", single_op))
        else:
            raise ExpressionError(
                "Unsupported character %r in expression" % unknown
            )
    if not tokens:
        raise ExpressionError("Expression is empty")
    return tokens


class _Parser:
    """Recursive-descent parser over a token list."""

    def __init__(self, tokens: List[Tuple[str, str]]) -> None:
        self.tokens = tokens
        self.pos = 0

    def peek(self) -> Tuple[str, str] | None:
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def next(self) -> Tuple[str, str]:
        token = self.tokens[self.pos]
        self.pos += 1
        return token

    def parse(self) -> Number:
        value = self.parse_expression()
        if self.pos != len(self.tokens):
            kind, text = self.peek()
            raise ExpressionError(
                "Unexpected %r in expression" % text
            )
        return value

    def parse_expression(self) -> Number:
        """expression := term (("+" | "-") term)*"""
        value = self.parse_term()
        while True:
            token = self.peek()
            if token and token[0] == "OP" and token[1] in ("+", "-"):
                self.next()
                rhs = self.parse_term()
                value = value + rhs if token[1] == "+" else value - rhs
            else:
                return value

    def parse_term(self) -> Number:
        """term := factor (("*" | "/") factor)*"""
        value = self.parse_factor()
        while True:
            token = self.peek()
            if token and token[0] == "OP" and token[1] in ("*", "/"):
                self.next()
                rhs = self.parse_factor()
                if token[1] == "*":
                    value = value * rhs
                else:
                    if rhs == 0:
                        raise DivisionByZeroError(
                            "Division by zero is not allowed"
                        )
                    value = value / rhs
            else:
                return value

    def parse_factor(self) -> Number:
        """factor := ("+" | "-") factor | atom ("**" factor)?"""
        token = self.peek()
        if token and token[0] == "OP" and token[1] in ("+", "-"):
            self.next()
            value = self.parse_factor()
            return value if token[1] == "+" else -value
        value = self.parse_atom()
        token = self.peek()
        if token and token[0] == "OP" and token[1] == "**":
            self.next()
            exponent = self.parse_factor()  # right-associative
            try:
                result = value ** exponent
            except (OverflowError, ZeroDivisionError) as exc:
                raise ExpressionError("Power operation failed") from exc
            if isinstance(result, complex) or (
                isinstance(result, float) and math.isinf(result)
            ):
                raise ExpressionError("Power operation overflowed")
            return result
        return value

    def parse_atom(self) -> Number:
        """atom := NUMBER | "(" expression ")" """
        token = self.peek()
        if token is None:
            raise ExpressionError("Expression ended unexpectedly")
        kind, text = token
        if kind == "NUMBER":
            self.next()
            return float(text) if ("." in text) else int(text)
        if kind == "LPAREN":
            self.next()
            value = self.parse_expression()
            closing = self.peek()
            if closing is None or closing[0] != "RPAREN":
                raise ExpressionError("Missing closing parenthesis ')'")
            self.next()
            return value
        if kind == "RPAREN":
            raise ExpressionError("Unexpected ')' in expression")
        raise ExpressionError("Unexpected %r in expression" % text)


def evaluate_expression(expression: str) -> Number:
    """Safely evaluate an arithmetic expression string.

    Supports +, -, *, /, ** (right-associative) and parentheses,
    decimals and negative numbers. Raises ExpressionError or
    DivisionByZeroError on invalid input. Never uses eval().
    """
    tokens = tokenize(expression)
    return _Parser(tokens).parse()