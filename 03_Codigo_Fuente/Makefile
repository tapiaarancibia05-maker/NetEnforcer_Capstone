.PHONY: lint test run

lint:
	black --check --line-length 100 src tests
	flake8 --max-line-length 100 src tests

test:
	pytest

run:
	netenforcer extract --all
	netenforcer diff --all
