from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def _save_profile(student_id: int = 10001):
    payload = {
        "student_id": student_id,
        "name": "张三",
        "age": 21,
        "school_name": "某某大学",
        "degree_level": "本科",
        "major": "计算机科学与技术",
        "gpa_value": 3.7,
        "gpa_scale": 4.0,
        "contacts": [
            {
                "contact_type": "邮箱",
                "contact_value": "zhangsan@example.com",
                "is_primary": True,
            }
        ],
        "intent_category_ids": [101],
        "current_city": "上海",
        "local_only": True,
        "expected_salary_min_month": 10000,
        "expected_salary_max_month": 15000,
        "optional_fields": {
            "skills": ["Python", "SQL", "FastAPI"],
            "projects": ["职业规划系统"],
            "internships": ["后端实习"],
        },
    }

    return client.put(
        "/api/v1/student/profile",
        headers={"X-Mock-Student-Id": str(student_id)},
        json=payload,
    )


def test_run_match_success() -> None:
    save_resp = _save_profile()
    assert save_resp.status_code == 200

    run_resp = client.post(
        "/api/v1/match/run",
        headers={"X-Mock-Student-Id": "10001"},
        json={"student_id": 10001, "top_k": 10},
    )
    assert run_resp.status_code == 200
    run_data = run_resp.json()["data"]
    assert run_data["task_type"] == "match_run"
    assert run_data["match_id"] > 0

    detail_resp = client.get(
        f"/api/v1/match/{run_data['match_id']}",
        headers={"X-Mock-Student-Id": "10001"},
    )
    assert detail_resp.status_code == 200
    detail_data = detail_resp.json()["data"]
    assert detail_data["student_id"] == 10001
    assert len(detail_data["top_jobs"]) == 10


def test_run_match_requires_saved_profile() -> None:
    run_resp = client.post(
        "/api/v1/match/run",
        headers={"X-Mock-Student-Id": "10002"},
        json={"student_id": 10002, "top_k": 10},
    )
    assert run_resp.status_code == 404
    assert run_resp.json()["code"] == "NOT_FOUND"


def test_run_match_rejects_non_10_top_k() -> None:
    _save_profile(10003)

    run_resp = client.post(
        "/api/v1/match/run",
        headers={"X-Mock-Student-Id": "10003"},
        json={"student_id": 10003, "top_k": 8},
    )
    assert run_resp.status_code == 422
    assert run_resp.json()["code"] == "VALIDATION_ERROR"
