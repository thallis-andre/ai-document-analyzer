#!/bin/bash

# AI Document Analyzer - Startup Script
# This script facilitates application startup

set -e

echo "🚀 Starting AI Document Analyzer..."

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker first."
    exit 1
fi

if ! command -v docker compose &> /dev/null; then
    echo "❌ Docker compose is not installed. Please install docker compose first."
    exit 1
fi

echo "✅ Docker and docker compose found"

# Check if .env file exists, otherwise create from example
if [ ! -f ".env" ]; then
    echo "📝 Creating .env file from example..."
    cp .env.example .env
    echo "✅ .env file created. You can edit it if necessary."
fi

# Build and start containers
echo "🔨 Building Docker images..."
docker compose build --no-cache

echo "🚀 Starting containers..."
docker compose up -d

echo "⏳ Waiting for containers to start..."
sleep 30

# Check if services are responding
echo "🔍 Checking if services are online..."

# Test MongoDB
if docker compose exec mongodb mongosh --eval "db.runCommand('ping')" > /dev/null 2>&1; then
    echo "✅ MongoDB is online"
else
    echo "⚠️ MongoDB is not ready yet. Please wait a few more seconds."
fi

# Test API
echo "🔍 Testing API..."
sleep 10

if curl -f http://localhost:8000/api/v1/health > /dev/null 2>&1; then
    echo "✅ API is online"
else
    echo "⚠️ API is not ready yet. Checking logs..."
    docker compose logs --tail=20 document-analyzer
fi

echo ""
echo "🎉 AI Document Analyzer started successfully!"
echo ""
echo "📊 Available services:"
echo "   • Main API: http://localhost:8000"
echo "   • Swagger Documentation: http://localhost:8000/docs"
echo "   • ReDoc: http://localhost:8000/redoc"
echo "   • MongoDB Admin: http://localhost:8081 (admin/aianalyzer2024)"
echo ""
echo "📝 To stop services: docker compose down"
echo "📋 To see logs in real time: docker compose logs -f"
echo "🔧 To rebuild: docker compose build --no-cache"
echo ""
echo "Happy analyzing! 🎯"