.PHONY: help run run-dev docker-up docker-down clean

help:
	@echo "Available commands:"
	@echo "  make run        - Run the application without auto-reload"
	@echo "  make run-dev    - Run the application with auto-reload (development)"
	@echo "  make docker-up  - Start Docker containers"
	@echo "  make docker-down- Stop Docker containers"
	@echo "  make clean      - Clean Python cache files"

run:
	uvicorn app.main:app --host 0.0.0.0 --port 8000

run-dev:
	uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload --reload-dir app

docker-up:
	docker-compose up

docker-up-build:
	docker-compose up --build

docker-down:
	docker-compose down

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete