.PHONY: install test lint typecheck format

install:
	poetry install

test:
	poetry run pytest

lint:
	poetry run ruff check src tests

typecheck:
	poetry run mypy src

format:
	poetry run ruff format src tests
