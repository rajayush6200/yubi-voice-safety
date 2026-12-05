.PHONY: run test benchmark seed clean

run:
	docker compose up --build

local-backend:
	python -m src.cli seed --file sample_data/sample_conversations.json
	uvicorn backend.app.main:app --host 0.0.0.0 --port 8000

local-frontend:
	cd frontend && npm run dev

seed:
	python -m src.cli seed --file sample_data/sample_conversations.json

test:
	pytest

benchmark:
	python -m benchmarks.run_benchmarks

clean:
	rm -f yubi_safety.db*
	rm -rf .pytest_cache __pycache__
