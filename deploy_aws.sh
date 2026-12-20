#!/bin/bash
# AWS EC2 Deployment Script for Quantitative Trading System

set -e

echo "🚀 Starting AWS EC2 Setup for Trading System..."

# Update system
sudo apt-get update
sudo apt-get upgrade -y

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER

# Install Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/download/v2.20.0/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# Install git
sudo apt-get install -y git

# Clone repository
git clone https://github.com/TC-balladeer/Strategy.git
cd Strategy

# Read paper credentials from the environment, never from committed values.
# An empty configuration keeps the prototype in mock mode.
umask 077
printf 'ALPACA_API_KEY=%s\nALPACA_API_SECRET=%s\nALPACA_BASE_URL=https://paper-api.alpaca.markets\nAWS_REGION=us-east-1\nDEPLOYMENT_ENV=production\n' "${ALPACA_API_KEY:-}" "${ALPACA_API_SECRET:-}" > .env

# Build Docker image
docker build -t quant-trading-system:latest .

# Create volumes for data persistence
docker volume create trading_data
docker volume create trading_logs

# Run container
docker run -d \
  --name quant-trader \
  --restart always \
  -p 8501:8501 \
  -p 8000:8000 \
  -v trading_data:/app/data \
  -v trading_logs:/app/logs \
  --env-file .env \
  quant-trading-system:latest

echo "✅ Docker container running!"
echo "📊 Dashboard available at: http://$(hostname -I | awk '{print $1}'):8501"

# Setup monitoring
docker logs -f quant-trader