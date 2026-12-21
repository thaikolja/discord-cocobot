#!/bin/bash
# Deployment script for the cocobot Docker container.
# Resets the checkout to origin/main, keeps the untracked .env, and
# rebuilds the single bot service. Postgres and Redis are not part of v4.
#
# Refuses to stop the running containers when .env still points only at
# PostgreSQL. Export warning_entries and visa_reminders, set DATABASE_PATH,
# and remove that DATABASE_URL first.

set -e

COCOBOT_DIR="/opt/discord/cocobot"

echo "🥥 Starting Cocobot Docker deployment..."

cd "$COCOBOT_DIR" || { echo "❌ Failed to change directory: $COCOBOT_DIR"; exit 1; }

if [ ! -f "$COCOBOT_DIR/docker-compose.yml" ]; then
    echo "❌ docker-compose.yml not found in $COCOBOT_DIR"
    exit 1
fi

if [ ! -f "$COCOBOT_DIR/.env" ]; then
    echo "❌ .env file not found"
    exit 1
fi

# Last assignment wins, same as a dotenv reader. Do not print the values.
db_url=$(grep -E '^[[:space:]]*DATABASE_URL=' .env | tail -1 | cut -d= -f2- | tr -d '"' | tr -d "'" | tr -d '[:space:]' || true)
db_path=$(grep -E '^[[:space:]]*DATABASE_PATH=' .env | tail -1 | cut -d= -f2- | tr -d '"' | tr -d "'" | tr -d '[:space:]' || true)

case "$db_url" in
    postgres://*|postgresql://*)
        if [ -z "$db_path" ]; then
            echo "❌ DATABASE_URL points at PostgreSQL and DATABASE_PATH is empty."
            echo "   Export warning_entries and visa_reminders, set DATABASE_PATH, and remove the PostgreSQL DATABASE_URL."
            echo "   The running containers were left in place."
            exit 1
        fi
        echo "⚠️ DATABASE_URL still names PostgreSQL. DATABASE_PATH is set, so the bot will use SQLite."
        ;;
esac

if docker compose version >/dev/null 2>&1; then
    COMPOSE="docker compose"
elif command -v docker-compose >/dev/null 2>&1; then
    COMPOSE="docker-compose"
else
    echo "❌ docker compose is not installed"
    exit 1
fi

echo "📂 Current directory: $(pwd)"

echo "📥 Resetting checkout to origin/main (keeps untracked .env)..."
git fetch origin
git reset --hard origin/main

echo "🛑 Stopping existing containers (if any)..."
$COMPOSE down --remove-orphans || echo "No containers to stop or already stopped"

echo "🔨 Building new Docker image..."
$COMPOSE build

echo "🚀 Starting services..."
$COMPOSE up -d

sleep 5

if $COMPOSE ps --status running --services 2>/dev/null | grep -qx cocobot \
    || $COMPOSE ps | grep -Eq "cocobot.*(Up|running)"; then
    echo "✅ Cocobot service is running successfully"
else
    echo "❌ Cocobot service failed to start"
    $COMPOSE logs cocobot
    exit 1
fi

echo "📋 Current container status:"
$COMPOSE ps

echo "🎉 Deployment complete! Cocobot is now running with the latest changes."
