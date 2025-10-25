#!/bin/bash

echo -e "Step 1: Creating sercrets file..."
bash scripts/create_secrets.sh

echo -e "Step 2: Creating virtual environment..."
python3.12 -m venv .venv        #Create virtual environment

echo -e "Step 3: Activating virtual environment..."
source .venv/bin/activate       #Activate virtual environment (macOS / Linux) 

echo -e "Step 4: Installing dependencies..."
pip install -r requirements.txt #Install dependencies

echo -e "Step 5: Installing package in editable mode..."
pip install -e .                #Install the package in editable mode (setup.py) for pytest
