from fastapi.testclient import TestClient

from casequeue.main import app


client = TestClient(app)


def test_lists_seed_claims() -> None:
    response = client.get("/claims")

    assert response.status_code == 200
    payload = response.json()
    assert len(payload) >= 2
    assert payload[0]["customer_name"] == "Lin Chen"


def test_creates_claim_with_default_status() -> None:
    response = client.post(
        "/claims",
        json={
            "customer_name": "Sam Rivera",
            "claim_type": "home",
            "amount": 875.5,
            "received_on": "2026-06-08",
        },
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["id"] > 2
    assert payload["status"] == "new"
    assert payload["reviewer"] is None


def test_missing_claim_returns_404() -> None:
    response = client.get("/claims/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Claim not found"


# --- Review Queue filtering ---


def test_review_queue_no_filters() -> None:
    response = client.get("/review-queue")
    assert response.status_code == 200
    assert len(response.json()) >= 2


def test_review_queue_filter_by_status() -> None:
    response = client.get("/review-queue", params={"status": "needs_info"})
    assert response.status_code == 200
    results = response.json()
    assert all(c["status"] == "needs_info" for c in results)
    assert any(c["customer_name"] == "Maya Patel" for c in results)


def test_review_queue_filter_by_reviewer() -> None:
    response = client.get("/review-queue", params={"reviewer": "Nora"})
    assert response.status_code == 200
    results = response.json()
    assert all(c["reviewer"] == "Nora" for c in results)


def test_review_queue_filter_by_claim_type() -> None:
    response = client.get("/review-queue", params={"claim_type": "travel"})
    assert response.status_code == 200
    results = response.json()
    assert all(c["claim_type"] == "travel" for c in results)


def test_review_queue_combined_filters() -> None:
    response = client.get(
        "/review-queue", params={"status": "needs_info", "claim_type": "device"}
    )
    assert response.status_code == 200
    results = response.json()
    assert all(c["status"] == "needs_info" and c["claim_type"] == "device" for c in results)


def test_review_queue_no_match() -> None:
    response = client.get("/review-queue", params={"status": "approved"})
    assert response.status_code == 200
    assert response.json() == []


# --- PATCH /claims/{id}/review ---


def test_review_update_status_and_note() -> None:
    response = client.patch(
        "/claims/1/review",
        json={"status": "approved", "note": "All documents verified.", "reviewer": "Alex"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "approved"
    assert payload["note"] == "All documents verified."
    assert payload["reviewer"] == "Alex"


def test_review_approved_requires_note() -> None:
    client.post(
        "/claims",
        json={
            "customer_name": "Test User",
            "claim_type": "travel",
            "amount": 100.0,
            "received_on": "2026-06-10",
        },
    )
    claims = client.get("/claims").json()
    new_claim = [c for c in claims if c["customer_name"] == "Test User"][0]

    response = client.patch(
        f"/claims/{new_claim['id']}/review",
        json={"status": "approved"},
    )
    assert response.status_code == 422


def test_review_rejected_requires_note() -> None:
    client.post(
        "/claims",
        json={
            "customer_name": "Test Reject",
            "claim_type": "device",
            "amount": 50.0,
            "received_on": "2026-06-10",
        },
    )
    claims = client.get("/claims").json()
    new_claim = [c for c in claims if c["customer_name"] == "Test Reject"][0]

    response = client.patch(
        f"/claims/{new_claim['id']}/review",
        json={"status": "rejected", "note": ""},
    )
    assert response.status_code == 422


def test_review_whitespace_only_note_rejected() -> None:
    client.post(
        "/claims",
        json={
            "customer_name": "Test Whitespace",
            "claim_type": "home",
            "amount": 200.0,
            "received_on": "2026-06-10",
        },
    )
    claims = client.get("/claims").json()
    new_claim = [c for c in claims if c["customer_name"] == "Test Whitespace"][0]

    response = client.patch(
        f"/claims/{new_claim['id']}/review",
        json={"status": "rejected", "note": "   "},
    )
    assert response.status_code == 422


def test_review_note_is_trimmed() -> None:
    response = client.patch(
        "/claims/2/review",
        json={"status": "rejected", "note": "  Insufficient evidence.  "},
    )
    assert response.status_code == 200
    assert response.json()["note"] == "Insufficient evidence."


def test_review_nonexistent_claim_returns_404() -> None:
    response = client.patch(
        "/claims/9999/review",
        json={"status": "needs_info", "note": "Hello"},
    )
    assert response.status_code == 404


def test_review_partial_update_reviewer_only() -> None:
    response = client.patch("/claims/1/review", json={"reviewer": "Bob"})
    assert response.status_code == 200
    assert response.json()["reviewer"] == "Bob"


# --- GET /summary ---


def test_summary_returns_status_counts_and_amounts() -> None:
    response = client.get("/summary")
    assert response.status_code == 200
    payload = response.json()
    assert isinstance(payload, list)
    statuses = {item["status"] for item in payload}
    assert len(statuses) > 0
    for item in payload:
        assert "count" in item
        assert "total_amount" in item
        assert item["count"] > 0
        assert item["total_amount"] > 0
