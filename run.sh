#!/bin/bash
# Shell script to run the GUI application
# Usage: ./run.sh [--dev] [--logs]

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
GUI_DIR="$SCRIPT_DIR/GUI"
APP_PATH="$GUI_DIR/app.py"

# Check if app.py exists
if [ ! -f "$APP_PATH" ]; then
    echo "Error: app.py not found at $APP_PATH"
    exit 1
fi

# Change to GUI directory
cd "$GUI_DIR" || exit 1

# Pass all arguments to the Python script
echo "Starting Dual AI Inquiry GUI..."
python3 app.py "$@"
