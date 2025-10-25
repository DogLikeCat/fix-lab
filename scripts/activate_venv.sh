#!/bin/bash

# Expected venv path
EXPECTED_VENV="$PWD/.venv"

# Check if we're inside a virtual environment
if [[ -n "$VIRTUAL_ENV" ]]; then
    if [[ "$VIRTUAL_ENV" != "$EXPECTED_VENV" ]]; then
        echo "Deactivating current virtual environment..."  
        deactivate
        source "$EXPECTED_VENV/bin/activate"
    fi
else
    source "$EXPECTED_VENV/bin/activate"
fi