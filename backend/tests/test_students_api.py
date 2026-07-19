def test_get_and_patch_current_student(api_client) -> None:
    current = api_client.get("/api/v1/students/current")
    assert current.status_code == 200
    assert current.json()["data"]["nickname"] == "泽洋同学"

    updated = api_client.patch("/api/v1/students/current", json={
        "nickname": "泽洋",
        "grade": "初三",
        "dailyQuestionGoal": 12,
    })
    assert updated.status_code == 200
    assert updated.json()["data"]["nickname"] == "泽洋"
    assert updated.json()["data"]["grade"] == "初三"
    assert updated.json()["data"]["dailyQuestionGoal"] == 12

    persisted = api_client.get("/api/v1/students/current")
    assert persisted.json()["data"]["nickname"] == "泽洋"
