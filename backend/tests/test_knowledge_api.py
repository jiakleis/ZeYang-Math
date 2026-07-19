from app.database.seed import import_knowledge_seed


def test_list_knowledge_points(api_client, db_session) -> None:
    imported = import_knowledge_seed(db_session)
    response = api_client.get("/api/v1/knowledge-points")
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["total"] == imported.total
    assert len(body["data"]["items"]) == imported.total
    assert "examCategory" in body["data"]["items"][0]
    assert "difficultyLevel" in body["data"]["items"][0]


def test_filter_knowledge_points_by_grade(api_client, db_session) -> None:
    import_knowledge_seed(db_session)
    response = api_client.get("/api/v1/knowledge-points", params={"grade": "初一"})
    assert response.status_code == 200
    items = response.json()["data"]["items"]
    assert items
    assert all("初一" in item["grades"] for item in items)
    assert all(item["name"] != "二次函数图像与性质" for item in items)


def test_filter_knowledge_points_by_exam_category(api_client, db_session) -> None:
    import_knowledge_seed(db_session)
    response = api_client.get("/api/v1/knowledge-points", params={"examCategory": "函数"})
    assert response.status_code == 200
    items = response.json()["data"]["items"]
    assert items
    assert all(item["examCategory"] == "函数" for item in items)


def test_filters_can_be_combined(api_client, db_session) -> None:
    import_knowledge_seed(db_session)
    response = api_client.get(
        "/api/v1/knowledge-points",
        params={"grade": "初二", "examCategory": "函数"},
    )
    items = response.json()["data"]["items"]
    assert {item["name"] for item in items} == {"平面直角坐标系", "一次函数图像与性质"}


def test_get_knowledge_point_detail_and_not_found(api_client, db_session) -> None:
    import_knowledge_seed(db_session)
    response = api_client.get("/api/v1/knowledge-points/FUNC_QUADRATIC_GRAPH")
    assert response.status_code == 200
    assert response.json()["data"]["code"] == "FUNC_QUADRATIC_GRAPH"

    missing = api_client.get("/api/v1/knowledge-points/NOT_FOUND")
    assert missing.status_code == 404
    assert missing.json()["error"] == {
        "code": "HTTP_ERROR",
        "message": "知识点不存在",
        "details": None,
    }
