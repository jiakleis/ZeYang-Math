def test_learning_data_endpoints_start_with_real_empty_data(api_client):
    errors = api_client.get("/api/v1/error-book")
    mastery = api_client.get("/api/v1/mastery")
    overview = api_client.get("/api/v1/learning-data/overview")

    assert errors.status_code == 200
    assert errors.json()["data"] == {"items": [], "total": 0}
    assert mastery.status_code == 200
    assert mastery.json()["data"] == {"items": [], "total": 0}
    assert overview.status_code == 200
    assert overview.json()["data"] == {
        "totalAnswers": 0,
        "accuracy": 0.0,
        "learningSeconds": 0,
        "masteredCount": 0,
        "knowledgePointCount": 0,
        "recentAccuracies": [],
        "todayAnswers": 0,
        "weeklyAnswers": 0,
        "weeklyAccuracy": 0.0,
        "errorCount": 0,
        "recentPractices": [],
    }
