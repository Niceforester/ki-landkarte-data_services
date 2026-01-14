#!/bin/bash
set -e

echo "Running tests..."
python -m pytest . --cov --cov-fail-under=70 --junit-xml=report.xml
echo "Passed tests."