#!/bin/bash
set -e

echo "Running ruff check..."
ruff check .

echo "Running ruff format check..."
ruff format --check .

echo "Running mypy..."
mypy .

echo "Running deadcode check..."
python -m vulture --exclude "**/shared/models/*.py,*/.venv/*.py,*/venv/*.py" .
# exclude model definitions and virtual env

echo "All checks passed!"
