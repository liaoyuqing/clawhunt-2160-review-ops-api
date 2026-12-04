PY ?= python

.PHONY: install migrate test check openapi

install:
	$(PY) -m pip install -r requirements-dev.txt

migrate:
	$(PY) -m alembic upgrade head

test:
	$(PY) -m pytest

openapi:
	$(PY) -m scripts.dump_openapi
