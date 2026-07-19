#!/bin/bash
# Setup script for Jasmine CLI development environment

set -e

echo "Setting up Jasmine CLI development environment..."

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "Creating Python virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip setuptools wheel

# Install dependencies
echo "Installing development dependencies..."
pip install -r requirements-dev.txt

# Install package in development mode
echo "Installing jasmine-cli in development mode..."
pip install -e .

echo "Setup complete! Virtual environment is ready."
echo ""
echo "To activate the environment, run:"
echo "  source venv/bin/activate"
echo ""
echo "To run tests:"
echo "  pytest"
echo ""
echo "To format code:"
echo "  black src/ tests/"
echo ""
echo "To lint code:"
echo "  ruff check src/ tests/"
echo ""
echo "To run the CLI:"
echo "  jasmine-cli show the current date"
