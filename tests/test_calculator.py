"""Unit tests for the pure calculator logic and expression parser."""

import pytest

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
from app.history import HISTORY_LIMIT, HistoryStore


class TestBasicOperations:
    def test_add(self):
        assert add(2, 3) == 5

    def test_subtract(self):
        assert subtract(10, 4) == 6

    def test_multiply(self):
        assert multiply(6, 7) == 42

    def test_divide(self):
        assert divide(10, 4) == 2.5

    def test_power(self):
        assert power(2, 10) == 1024

    def test_divide_by_zero_raises(self):
        with pytest.raises(DivisionByZeroError):
            divide(5, 0)

    def test_divide_by_zero_float(self):
        with pytest.raises(DivisionByZeroError):
            divide(5, 0.0)


class TestNegativeAndDecimal:
    def test_add_negatives(self):
        assert add(-2, -3) == -5

    def test_subtract_to_negative(self):
        assert subtract(3, 10) == -7

    def test_multiply_negative(self):
        assert multiply(-3, 4) == -12

    def test_decimal_values(self):
        assert add(0.1, 0.2) == pytest.approx(0.3)

    def test_decimal_divide(self):
        assert divide(1.5, 0.5) == 3

    def test_decimal_power(self):
        assert power(9, 0.5) == pytest.approx(3.0)


class TestExpressionParser:
    @pytest.mark.parametrize(
        "expression, expected",
        [
            ("2 + 3", 5),
            ("10 - 4", 6),
            ("6 * 7", 42),
            ("10 / 4", 2.5),
            ("2 ** 10", 1024),
            ("2 + 3 * 4", 14),  # precedence
            ("(2 + 3) * 4", 20),  # parentheses
            ("2 * 3 + 4 * 5", 26),
            ("100 - 20 * 3", 40),
            ("2 ** 3 ** 2", 512),  # right-associative exponent
            ("(+5) * 2", 10),  # unary plus
            ("2 * (-3)", -6),  # unary minus
            ("-(2 ** 2)", -4),  # unary minus over a power
            ("-5 + 3", -2),  # unary minus on a literal
            ("-3.5 * 2", -7.0),
            ("((1 + 2) * (3 + 4))", 21),
            ("(1 + 2) * 3 + 4", 13),
            (" 7 + 1 ", 8),  # surrounding whitespace
        ],
    )
    def test_valid_expressions(self, expression, expected):
        assert evaluate_expression(expression) == pytest.approx(expected)

    @pytest.mark.parametrize(
        "expression",
        [
            "",
            "   ",
            "2 +",
            "(2 + 3",
            "2 + 3)",
            "2 3",
            "2 + 3 *",
            "abc",
            "2 % 3",
            "2 ^ 3",
            "2 & 3",
            "foo(1,2)",
            "[1 + 2]",
            "2 + ;",
        ],
    )
    def test_invalid_expressions(self, expression):
        with pytest.raises(ExpressionError):
            evaluate_expression(expression)

    def test_expression_division_by_zero(self):
        with pytest.raises(DivisionByZeroError):
            evaluate_expression("10 / (3 - 3)")

    def test_power_with_huge_result(self):
        # Python float ** never raises OverflowError for positive bases;
        # the value simply grows.
        result = evaluate_expression("99999999999999999999.0 ** 2")
        assert result == pytest.approx(1e+40)

    def test_unary_operator_without_operand_rejected(self):
        with pytest.raises(ExpressionError):
            evaluate_expression("* 5")


class TestHistoryStore:
    def test_newest_first(self):
        store = HistoryStore(limit=5)
        store.add("add", "1 + 1", 2)
        store.add("add", "2 + 2", 4)
        entries = store.list()
        assert [e["expression"] for e in entries] == ["2 + 2", "1 + 1"]

    def test_limit_is_respected(self):
        store = HistoryStore(limit=HISTORY_LIMIT)
        for i in range(35):
            store.add("add", f"{i} + 0", i)
        entries = store.list()
        assert len(entries) == HISTORY_LIMIT
        assert entries[0]["result"] == 34
        assert entries[-1]["result"] == 15

    def test_clear(self):
        store = HistoryStore()
        store.add("add", "1 + 1", 2)
        store.clear()
        assert store.list() == []

    def test_entry_fields(self):
        store = HistoryStore()
        store.add("multiply", "3 * 4", 12)
        entry = store.list()[0]
        assert set(entry) == {"operation", "expression", "result", "timestamp"}
        assert entry["operation"] == "multiply"