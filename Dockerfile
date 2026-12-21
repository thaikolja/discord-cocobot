# Dockerfile - builds the bot image
#
# WHAT THIS FILE DOES:
#   Builds a small Python 3.12 image, installs requirements.txt, and runs main.py as appuser.
#   The entrypoint starts as root only long enough to make /app/data and /app/logs writable, then drops to appuser.
#   Stops cleanly on SIGTERM and reports container health by checking that the bot process is alive.
#
# WHAT YOU MUST / CAN DO HERE:
#   - MUST: Nothing. Usually used through `docker compose up -d --build`.
#   - CAN:  Build directly: `docker build -t cocobot .` and `docker run --env-file .env -v ./data:/app/data -v ./logs:/app/logs cocobot`.
#   - CAN:  Change the Python version in the FROM line (3.10 - 3.15).
#
# AVAILABLE VARIABLES / EXPORTS:
#   Image workdir /app, data in /app/data, logs in /app/logs, user appuser

# Use a slim Python 3.12 image as the base
FROM python:3.12-slim

# Make sure Python doesn't write .pyc files
ENV PYTHONDONTWRITEBYTECODE=1
# Make sure output shows up in the logs immediately
ENV PYTHONUNBUFFERED=1

# Set /app as the working folder inside the container
WORKDIR /app

# Copy only requirements.txt first so Docker can cache the install step
COPY requirements.txt .
# Install all dependencies without keeping a download cache
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the project into the container
COPY . .

# Create the non-root user. Do not switch to it yet: mounted ./data and ./logs
# are often owned by root, and only root can hand them to appuser at start.
RUN useradd --create-home --shell /usr/sbin/nologin appuser && mkdir -p /app/data /app/logs

# Ask Docker to stop the bot with SIGTERM, which cocobot handles with a clean shutdown
STOPSIGNAL SIGTERM

# Check every 30 seconds that the bot process (python3 main.py) is still running
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD ["python3", "-c", "import pathlib, sys; sys.exit(0 if any(b'main.py' in p.read_bytes() for p in pathlib.Path('/proc').glob('[0-9]*/cmdline')) else 1)"]

# Fix /app/data and /app/logs, drop to appuser, then run the command
ENTRYPOINT ["python3", "scripts/docker-entrypoint.py"]

# Start the bot
CMD ["python3", "main.py"]
