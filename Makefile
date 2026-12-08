.PHONY: up down temporal-dev seed reset test api ui

up:
	docker-compose up -d

down:
	docker-compose down

temporal-dev:
	temporal server start-dev --db-filename temporal.db

seed:
	python -m scripts.seed_db

reset:
	python -m scripts.reset_demo

test:
	pytest tests/ -v

api:
	uvicorn api.main:app --reload --port 8000

ui:
	streamlit run ui/app.py
worker:
	python -m workflows.worker
cli:
	python -m ui.cli
eval:
	pytest eval/ -v -m integration

eval-report:
	python -m eval.run_eval_report
demo:
	python -m scripts.final_smoke_test
