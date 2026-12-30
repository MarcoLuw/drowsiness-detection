from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from config import Settings
from schema import CaseCreate
from services.supervisor.main import create_app


@pytest.fixture
def client():
    settings = Settings()
    key = settings.secrets.internal_api_key.get_secret_value()
    with TestClient(create_app(settings), headers={"X-API-Key": key}) as client:
        yield client


@pytest.fixture
def create_case(client, jpeg, drowsy_answer):
    case = CaseCreate(
        check_id=uuid4(),
        p_drowsy=0.64,
        threshold=0.8,
        observations=drowsy_answer.observations(),
    )

    def send(photo: bytes = jpeg):
        return client.post(
            "/cases", data={"data": case.model_dump_json()}, files={"photo": ("p.jpg", photo)}
        )

    return send


def test_case_is_decided_once_and_its_photo_deleted(client, create_case):
    url = f"/cases/{create_case().json()['check_id']}"
    assert client.get(f"{url}/photo").status_code == 200

    decided = client.post(f"{url}/decision", json={"decision": "allow"})

    assert decided.json()["status"] == "allowed"
    assert client.get(f"{url}/photo").status_code == 404
    assert client.get("/cases", params={"status": "pending"}).json() == []
    assert client.post(f"{url}/decision", json={"decision": "deny"}).status_code == 409


def test_same_case_sent_twice_is_kept_once(client, create_case):
    assert [create_case().status_code, create_case().status_code] == [201, 200]
    assert len(client.get("/cases").json()) == 1


def test_file_that_is_not_a_photo_is_refused(create_case):
    response = create_case(photo=b"not a photo")

    assert response.status_code == 415
    assert response.json()["error"]["code"] == "unsupported_type"


def test_api_key_is_required(client):
    assert client.get("/cases", headers={"X-API-Key": "wrong"}).status_code == 401
