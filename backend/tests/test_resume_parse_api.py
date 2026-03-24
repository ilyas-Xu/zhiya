from io import BytesIO

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_resume_parse_flow_success() -> None:
    upload_response = client.post(
        "/api/v1/resume/upload",
        headers={"X-Mock-Student-Id": "10001"},
        files={
            "file": (
                "resume.docx",
                BytesIO(b"resume content"),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert upload_response.status_code == 201
    resume_file_id = upload_response.json()["data"]["resume_file_id"]

    parse_response = client.post(
        "/api/v1/resume/parse",
        headers={"X-Mock-Student-Id": "10001"},
        json={"resume_file_id": resume_file_id},
    )
    assert parse_response.status_code == 200
    task_id = parse_response.json()["data"]["task_id"]

    result_response = client.get(
        f"/api/v1/resume/parse/result/{task_id}",
        headers={"X-Mock-Student-Id": "10001"},
    )
    assert result_response.status_code == 200
    result = result_response.json()["data"]
    assert result["parse_status"] == "parsed"
    assert "parsed_profile" in result
    assert isinstance(result["field_suggestions"], list)


def test_resume_parse_rejects_other_student_file() -> None:
    upload_response = client.post(
        "/api/v1/resume/upload",
        headers={"X-Mock-Student-Id": "10001"},
        files={"file": ("resume.pdf", BytesIO(b"resume content"), "application/pdf")},
    )
    resume_file_id = upload_response.json()["data"]["resume_file_id"]

    parse_response = client.post(
        "/api/v1/resume/parse",
        headers={"X-Mock-Student-Id": "10002"},
        json={"resume_file_id": resume_file_id},
    )
    assert parse_response.status_code == 403
    assert parse_response.json()["code"] == "FORBIDDEN"
