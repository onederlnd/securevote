#!/bin/bash

# =============================================================================
# ship.sh — commit and push to GitHub
# Usage: bash scripts/ship.sh "your commit message"
# =============================================================================

if [ -z "$1" ]; then
    echo "[Error] No commit message provided."
    echo "Usage: bash scripts/ship.sh \"your commit message\""
    exit 1
fi

git add .
git commit -m "$1"
git push

echo "[Done] Shipped: $1"