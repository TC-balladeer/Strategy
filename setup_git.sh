#!/bin/bash
# Git setup and push to GitHub
# Usage: bash setup_git.sh

set -e

echo "🚀 Initializing git repository for Strategy..."

# Navigate to project directory
cd "$(dirname "$0")"

# Check if git repo already exists
if [ -d .git ]; then
    echo "ℹ️ Git repository already exists"
else
    echo "📝 Initializing git repository..."
    git init
    git config user.name "TC-balladeer"
    git config user.email "tc-balladeer@trading.systems"
fi

# Add all files
echo "📦 Staging files..."
git add .

# Check status
if [ -z "$(git status --porcelain)" ]; then
    echo "✅ All files already committed"
    exit 0
fi

# Commit
echo "💾 Committing changes..."
git commit -m "Initial commit: Quantitative trading system with aggressive leverage and Bloomberg dashboard

- Advanced trading strategies with dynamic leverage (1x-100x)
- Auto-sell profit-taking mechanism
- Bloomberg-style professional dashboard
- Live paper trading integration
- Docker containerization for cloud deployment
- Risk management with VaR/CVaR
- ML-driven signal generation with ensemble models
- Production-ready infrastructure"

# Add remote
echo "🌐 Setting up GitHub remote..."
REPO_URL="https://github.com/TC-balladeer/Strategy.git"

if git remote -v | grep -q "$REPO_URL"; then
    echo "ℹ️ Remote already configured"
else
    git remote add origin "$REPO_URL"
fi

# Push to GitHub
echo "📤 Pushing to GitHub..."
git branch -M main
git push -u origin main

echo "✅ Successfully pushed to GitHub!"
echo "🎉 Repository: $REPO_URL"
echo "📊 View at: https://github.com/TC-balladeer/Strategy"