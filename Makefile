.PHONY: all data test results site
all: data results test site
data:
	uv run python src/fetch.py
results:
	uv run python src/intraday.py
	uv run python src/exposures.py SPY
	uv run python src/ghost.py
	uv run python src/power.py
	uv run python src/tests_primary.py
	uv run python src/tests_extra.py
	uv run python src/independent.py
	uv run python src/verdicts.py
	uv run python src/checks.py
test:
	uv run pytest -q
site:
	uv run python src/build_site.py
