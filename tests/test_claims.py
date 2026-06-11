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
