import os

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    if os.environ.get("POSTGRES_DB") != "delivery_lab_test":
        pytest.fail("Tests require POSTGRES_DB=delivery_lab_test")

    with TestClient(app) as test_client:
        yield test_client


def test_short_title_is_rejected_without_creating_task(client):
    before = client.get("/tasks")
    assert before.status_code == 200

    response = client.post("/tasks", json={"title": "ab"})
    assert response.status_code == 422

    after = client.get("/tasks")
    assert after.status_code == 200
    assert after.json() == before.json()

def test_valid_task_can_be_created_and_listed(client):
    response = client.post("/tasks", json={"title": "abc"})
    assert response.status_code == 201

    created = response.json()
    assert created["title"] == "abc"
    assert created["id"] > 0
    assert "created_at" in created

    listed = client.get("/tasks")
    assert listed.status_code == 200
    assert created in listed.json()