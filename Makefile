.PHONY: install test lint format run docker

install:
	python -m pip install -e ".[dev]"

test:
	python -m pytest -q

lint:
	ruff check .
	ruff format --check .

format:
	ruff check --fix .
	ruff format .

run:
	reliefmesh --help

docker:
	docker build -t relief-logistics-simulator .
	docker run --rm relief-logistics-simulator
