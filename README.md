# CaseQueue

CaseQueue is a small FastAPI service for tracking customer cases that need manual review. The starter version only supports creating cases, listing them, and reading one case by id.

## Setup

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"
.venv/bin/python -m pytest -q
```

## Run

```bash
.venv/bin/uvicorn casequeue.main:app --reload
```
