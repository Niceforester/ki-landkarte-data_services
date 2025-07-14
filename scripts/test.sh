#!/bin/bash
set -e

echo "Running crawler tests..."
python -m pytest crawler/
echo "Passed crawler tests."

echo "Running extractor tests..."
python -m pytest extractor/
echo "Passed extractor tests."

echo "Running updater tests..."
python -m pytest updater/
echo "Passed updater tests."

echo "Running shared tests..."
python -m pytest shared/
echo "Passed shared tests."