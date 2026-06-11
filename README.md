# CaseQueue

CaseQueue is a small FastAPI service for tracking customer cases that need manual review.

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

## API Endpoints

### `GET /claims`

List all claims.

### `POST /claims`

Create a new claim. Body fields: `customer_name`, `claim_type`, `amount`, `received_on`.

### `GET /claims/{claim_id}`

Retrieve a single claim by ID. Returns 404 if not found.

### `GET /review-queue`

Returns claims filtered by optional query parameters:

| Parameter    | Type   | Description                    |
|--------------|--------|--------------------------------|
| `status`     | string | Filter by status (`new`, `needs_info`, `approved`, `rejected`) |
| `reviewer`   | string | Filter by assigned reviewer    |
| `claim_type` | string | Filter by claim type           |

All parameters are optional and can be combined.

### `PATCH /claims/{claim_id}/review`

Update review information on a claim. Body fields (all optional):

| Field      | Type   | Description                           |
|------------|--------|---------------------------------------|
| `status`   | string | New status                            |
| `reviewer` | string | Assigned reviewer                     |
| `note`     | string | Review note (trimmed before saving)   |

**Validation rules:**

- When the resulting status is `approved` or `rejected`, a non-empty note (after trimming whitespace) is required. If the note is missing or blank, returns 422.
- Returns 404 if the claim ID does not exist.

### `GET /summary`

Returns per-status aggregation of claim counts and total amounts, useful for daily standups.

Response example:

```json
[
  {"status": "new", "count": 3, "total_amount": 1500.0},
  {"status": "needs_info", "count": 1, "total_amount": 1299.0}
]
```
