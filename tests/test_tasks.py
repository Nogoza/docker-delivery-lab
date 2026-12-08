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

def test_task_can_be_retrieved_by_id(client):
    created_response = client.post("/tasks", json={"title": "Detay testi"})
    assert created_response.status_code == 201

    created = created_response.json()
    task_id = created["id"]

    response = client.get(f"/tasks/{task_id}")
    assert response.status_code == 200
    assert response.json() == created

def test_missing_task_returns_404(client):
    listed = client.get("/tasks")
    assert listed.status_code == 200

    existing_ids = [task["id"] for task in listed.json()]
    missing_id = max(existing_ids, default=0) + 1

    response = client.get(f"/tasks/{missing_id}")
    assert response.status_code == 404
    assert response.json() == {"detail": "Task not found"}

def test_non_integer_task_id_is_rejected(client):
    response = client.get("/tasks/abc")
    assert response.status_code == 422

def test_task_title_can_be_updated(client):
    created_response = client.post("/tasks", json={"title": "Eski baslik"})
    assert created_response.status_code == 201

    created = created_response.json()
    task_id = created["id"]
    expected = {**created, "title": "Yeni baslik"}

    response = client.patch(
        f"/tasks/{task_id}",
        json={"title": "Yeni baslik"},
    )

    assert response.status_code == 200
    assert response.json() == expected

    retrieved = client.get(f"/tasks/{task_id}")
    assert retrieved.status_code == 200
    assert retrieved.json() == expected

def test_updating_missing_task_returns_404(client):
    listed = client.get("/tasks")
    assert listed.status_code == 200

    existing_ids = [task["id"] for task in listed.json()]
    missing_id = max(existing_ids, default=0) + 1

    response = client.patch(
        f"/tasks/{missing_id}",
        json={"title": "Yeni baslik"},
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Task not found"}

    after = client.get("/tasks")
    assert after.status_code == 200
    assert after.json() == listed.json()


def test_short_update_title_is_rejected_without_changing_task(client):
    created_response = client.post("/tasks", json={"title": "Korunacak baslik"})
    assert created_response.status_code == 201

    created = created_response.json()
    task_id = created["id"]

    response = client.patch(
        f"/tasks/{task_id}",
        json={"title": "ab"},
    )

    assert response.status_code == 422

    retrieved = client.get(f"/tasks/{task_id}")
    assert retrieved.status_code == 200
    assert retrieved.json() == created

def test_task_can_be_deleted(client):
    created_response = client.post("/tasks", json={"title": "Silinecek baslik"})
    assert created_response.status_code == 201

    created = created_response.json()
    task_id = created["id"]

    response = client.delete(f"/tasks/{task_id}")
    assert response.status_code == 204

    assert response.content == b""

    retrieved = client.get(f"/tasks/{task_id}")
    assert retrieved.status_code == 404
    assert retrieved.json() == {"detail": "Task not found"}

def test_deleting_task_twice_returns_404(client):
    created_response = client.post("/tasks", json={"title": "Silinecek baslik"})
    assert created_response.status_code == 201

    created = created_response.json()
    task_id = created["id"]

    first_delete = client.delete(f"/tasks/{task_id}")
    assert first_delete.status_code == 204
    assert first_delete.content == b""


    second_delete = client.delete(f"/tasks/{task_id}")
    assert second_delete.status_code == 404
    assert second_delete.json() == {"detail": "Task not found"}