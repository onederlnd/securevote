#!/bin/bash

source .venv/bin/activate

trap "kill 0" EXIT  # ← kills all child processes on exit

flask run &
cd frontend && npm run dev