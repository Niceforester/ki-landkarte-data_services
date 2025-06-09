#!/bin/bash
set -e

echo "Running crawler tests..."
python3 -m pytest crawler/
echo "Passed crawler tests."

echo "Running extractor tests..."
python3 -m pytest extractor/
echo "Passed extractor tests."

echo "Running updater tests..."
python3 -m pytest updater/
echo "Passed updater tests."