# PowerShell Git setup and push to GitHub
# Usage: .\setup_git.ps1

Write-Host "🚀 Initializing git repository for Strategy..." -ForegroundColor Green

# Set location to script directory
Set-Location $PSScriptRoot

# Check if git repo already exists
if (Test-Path .git) {
    Write-Host "ℹ️ Git repository already exists" -ForegroundColor Yellow
} else {
    Write-Host "📝 Initializing git repository..." -ForegroundColor Cyan
    & git init
    & git config user.name "TC-balladeer"
    & git config user.email "tc-balladeer@trading.systems"
}

# Add all files
Write-Host "📦 Staging files..." -ForegroundColor Cyan
& git add .

# Check status
$status = & git status --porcelain
if ([string]::IsNullOrWhiteSpace($status)) {
    Write-Host "✅ All files already committed" -ForegroundColor Green
    exit 0
}

# Commit
Write-Host "💾 Committing changes..." -ForegroundColor Cyan
& git commit -m "Initial commit: Quantitative trading system with aggressive leverage and Bloomberg dashboard

- Advanced trading strategies with dynamic leverage (1x-100x)
- Auto-sell profit-taking mechanism
- Bloomberg-style professional dashboard
- Live paper trading integration
- Docker containerization for cloud deployment
- Risk management with VaR/CVaR
- ML-driven signal generation with ensemble models
- Production-ready infrastructure"

# Add remote
Write-Host "🌐 Setting up GitHub remote..." -ForegroundColor Cyan
$REPO_URL = "https://github.com/TC-balladeer/Strategy.git"

$remotes = & git remote -v
if ($remotes -match [regex]::Escape($REPO_URL)) {
    Write-Host "ℹ️ Remote already configured" -ForegroundColor Yellow
} else {
    & git remote add origin $REPO_URL
}

# Push to GitHub
Write-Host "📤 Pushing to GitHub..." -ForegroundColor Cyan
& git branch -M main
& git push -u origin main

Write-Host "✅ Successfully pushed to GitHub!" -ForegroundColor Green
Write-Host "🎉 Repository: $REPO_URL" -ForegroundColor Green
Write-Host "📊 View at: https://github.com/TC-balladeer/Strategy" -ForegroundColor Cyan