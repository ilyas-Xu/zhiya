from io import BytesIO

from fastapi.testclient import TestClient

from app.main import app
from app.services.task_service import task_service


client = TestClient(app)


def test_healthcheck_uses_unified_response() -> None:
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    body = response.json()
    assert body["code"] == "OK"
    assert body["message"] == "success"
    assert body["data"]["status"] == "ok"


def test_healthcheck_returns_trace_id_header() -> None:
    response = client.get("/api/v1/health")

    assert response.headers["X-Trace-Id"] == response.json()["trace_id"]


def test_student_endpoint_requires_mock_header() -> None:
    response = client.post("/api/v1/resume/upload", files={"file": ("resume.pdf", b"resume", "application/pdf")})

    assert response.status_code == 400
    assert response.json()["code"] == "MOCK_HEADER_REQUIRED"


def test_mock_headers_cannot_conflict() -> None:
    response = client.post(
        "/api/v1/files/upload",
        headers={"X-Mock-Student-Id": "10001", "X-Mock-Admin-Id": "90001"},
        files={"file": ("resume.pdf", b"resume", "application/pdf")},
    )

    assert response.status_code == 400
    assert response.json()["code"] == "MOCK_HEADER_CONFLICT"


def test_file_upload_returns_unified_payload() -> None:
    response = client.post(
        "/api/v1/files/upload",
        headers={"X-Mock-Student-Id": "10001"},
        data={"category": "resume"},
        files={"file": ("resume.pdf", BytesIO(b"resume"), "application/pdf")},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["code"] == "OK"
    assert body["data"]["uploaded_by"]["role"] == "student"
    assert body["data"]["category"] == "resume"


def test_task_query_returns_task_status() -> None:
    task = task_service.create_task(
        task_type="match_run",
        task_params={"student_id": 10001},
        status="pending",
        trace_id="trace-for-test",
    )

    response = client.get(f"/api/v1/tasks/{task.task_id}", headers={"X-Mock-Student-Id": "10001"})

    assert response.status_code == 200
    body = response.json()
    assert body["data"]["task_id"] == task.task_id
    assert body["data"]["status"] == "pending"
