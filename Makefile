# Airport reference data MDM
export PYTHONPATH := src
PY := python3
DB := airport_mdm.db
PORT ?= 8080

.PHONY: all check ddl load validate scorecard docs test test-py test-web fixtures demo serve web clean

all: check ddl load validate docs test

check:            ## validate the canonical model itself
	$(PY) -m mdm.cli check-model

ddl:              ## regenerate the physical schema
	$(PY) -m mdm.cli ddl --out db/schema.sql

load:             ## create the database and load the baseline
	rm -f $(DB) $(DB)-wal $(DB)-shm
	$(PY) -m mdm.cli load --valid-from 2026-05-14

validate:         ## run the data quality gate (fails on any ERROR)
	$(PY) -m mdm.cli validate

scorecard:        ## per-entity completeness and conformity
	$(PY) -m mdm.cli scorecard

docs:             ## regenerate glossary, diagrams, standards and rule catalogue
	$(PY) -m mdm.cli docs

test: test-py test-web

test-py:          ## model, store, quality, view and HTTP API tests
	$(PY) -m unittest discover -s tests

test-web:         ## console rendering tests, against captured API payloads
	node tests/test_web.mjs

fixtures:         ## re-capture the console test payloads from a running server
	$(PY) tests/capture_fixtures.py

demo:             ## governed change walkthrough on the command line
	$(PY) demo.py

serve web:        ## run the console and JSON API on $(PORT)
	$(PY) -m mdm.cli serve --port $(PORT)

clean:
	rm -f $(DB) $(DB)-wal $(DB)-shm
	find . -name __pycache__ -type d -exec rm -rf {} +
