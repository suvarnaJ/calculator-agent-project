<!-- Written by Euron Code after each task. It is rewritten automatically: put your own rules in
     another file in .euron/rules/. -->

# Learned in this project

- Tests: `.\.venv\Scripts\python.exe -m pytest tests 2>&1 | Select-Object -Last 2` works here (passed 1x, last 2026-12-08). Use it to verify changes.
- Tests: `.\.venv\Scripts\python.exe -m pytest tests 2>&1 | Select-Object -Last 3` works here (passed 1x, last 2026-12-08). Use it to verify changes.
- Tests: `.\.venv\Scripts\python.exe -m pytest "tests/test_calculator.py::TestExpressionParser::test_valid_expressions[2 + 3-5]" …` has failed 2x and never passed; check why before relying on it.
- Tests: `.\.venv\Scripts\python.exe -m pytest tests 2>&1 | Select-Object -Last 8` has failed 2x and never passed; check why before relying on it.

## Security (from .euron/security/assessment.md)
- This code base has had: eval/exec of dynamic code (SEC010). Avoid eval/exec; parse the data (json, ast.literal_eval) or map inputs to known functions. Do not add more; fix the existing ones when you touch those files.
