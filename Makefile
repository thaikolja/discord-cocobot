# Makefile - handy shortcuts
#
# WHAT THIS FILE DOES:
#   Provides short commands for installing, running, testing and Docker.
#
# WHAT YOU MUST / CAN DO HERE:
#   - MUST: Nothing.
#   - CAN:  Run `make help` to list all commands.
#   - CAN:  Use the venv automatically if .venv exists; override with `make run PYTHON=python3.12`.
#
# AVAILABLE VARIABLES / EXPORTS:
#   help, install, install-req, run, test, docker-up, docker-down, docker-logs

# Use the virtual environment's Python if .venv exists, otherwise the system python3
ifeq ($(origin PYTHON), undefined)
ifneq ($(wildcard .venv/bin/python),)
PYTHON := .venv/bin/python
else
PYTHON := python3
endif
endif

# Show the available commands by default
.DEFAULT_GOAL := help

# None of these targets create files with these names
.PHONY: help install install-req run test docker-up docker-down docker-logs

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-13s %s\n", $$1, $$2}'

install: ## Install the project in editable mode (pip install -e .)
	$(PYTHON) -m pip install -e .

install-req: ## Install dependencies from requirements.txt
	$(PYTHON) -m pip install -r requirements.txt

run: ## Start the bot locally
	$(PYTHON) main.py

test: ## Run the tests
	$(PYTHON) -m unittest discover -s tests -v

docker-up: ## Build and start the bot in Docker (background)
	docker compose up -d --build

docker-down: ## Stop the Docker container
	docker compose down

docker-logs: ## Follow the Docker logs
	docker compose logs -f
