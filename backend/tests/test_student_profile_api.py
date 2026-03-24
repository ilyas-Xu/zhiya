from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def _build_payload(student_id: int = 10001):
    return {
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
            "skills": ["Python", "SQL"],
            "projects": ["职业规划系统"],
        },
    }


def test_save_student_profile_success() -> None:
    response = client.put(
        "/api/v1/student/profile",
        headers={"X-Mock-Student-Id": "10001"},
        json=_build_payload(),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["code"] == "OK"
    assert body["data"]["student_id"] == 10001
    assert body["data"]["profile_version"].startswith("v")


def test_save_student_profile_forbidden_when_identity_mismatch() -> None:
    response = client.put(
        "/api/v1/student/profile",
        headers={"X-Mock-Student-Id": "10001"},
        json=_build_payload(student_id=10002),
    )

    assert response.status_code == 403
    assert response.json()["code"] == "FORBIDDEN"


def test_generate_profile_success() -> None:
    save_response = client.put(
        "/api/v1/student/profile",
        headers={"X-Mock-Student-Id": "10001"},
        json=_build_payload(),
    )
    assert save_response.status_code == 200

    generate_response = client.post(
        "/api/v1/student/profile/generate",
        headers={"X-Mock-Student-Id": "10001"},
        json={"student_id": 10001},
    )

    assert generate_response.status_code == 200
    body = generate_response.json()
    assert body["code"] == "OK"
    assert body["data"]["completeness_score"] >= 0
    assert body["data"]["competitiveness_score"] >= 0
    assert isinstance(body["data"]["tags"], list)


def test_list_score_histories_success() -> None:
    client.put(
        "/api/v1/student/profile",
        headers={"X-Mock-Student-Id": "10001"},
        json=_build_payload(),
    )
    client.post(
        "/api/v1/student/profile/generate",
        headers={"X-Mock-Student-Id": "10001"},
        json={"student_id": 10001},
    )

    response = client.get(
        "/api/v1/student/profile/score-histories?page=1&page_size=20",
        headers={"X-Mock-Student-Id": "10001"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["code"] == "OK"
    assert "items" in body["data"]
    assert "total" in body["data"]
