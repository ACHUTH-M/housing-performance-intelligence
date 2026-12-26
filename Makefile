full:
	python -m src.pipeline

sample:
	python -m src.pipeline --small

check:
	python -m ruff check src tests
	python -m pytest -q
