from sqlalchemy import func, select

from app.models import Question
from tests.ai_candidate_test_helpers import make_candidate


def test_candidate_list_and_detail_api(api_client, db_session) -> None:
    candidate = make_candidate(db_session)
    listing = api_client.get("/api/v1/ai/candidates")
    detail = api_client.get(f"/api/v1/ai/candidates/{candidate.id}")
    assert listing.status_code == 200
    assert listing.json()["data"]["total"] == 1
    assert detail.status_code == 200
    assert detail.json()["data"]["candidateStatus"] == "review_pending"


def test_candidate_approve_and_publish_api(api_client, db_session) -> None:
    candidate = make_candidate(db_session)
    approve = api_client.post(
        f"/api/v1/ai/candidates/{candidate.id}/approve",
        json={"reviewerId": "teacher-1", "comment": "通过"},
    )
    publish = api_client.post(f"/api/v1/ai/candidates/{candidate.id}/publish")
    assert approve.status_code == 200
    assert approve.json()["data"]["candidateStatus"] == "approved"
    assert publish.status_code == 200
    assert publish.json()["data"]["sourceType"] == "ai"
    assert publish.json()["data"]["validationStatus"] == "valid"
    assert db_session.scalar(select(func.count()).select_from(Question)) == 1


def test_candidate_reject_and_archive_api(api_client, db_session) -> None:
    candidate = make_candidate(db_session)
    reject = api_client.post(
        f"/api/v1/ai/candidates/{candidate.id}/reject",
        json={"reviewerId": "teacher-1", "comment": "拒绝"},
    )
    archive = api_client.post(f"/api/v1/ai/candidates/{candidate.id}/archive")
    assert reject.status_code == 200
    assert archive.status_code == 200
    assert archive.json()["data"]["candidateStatus"] == "archived"
    assert db_session.scalar(select(func.count()).select_from(Question)) == 0


def test_api_does_not_offer_generic_status_patch(api_client, db_session) -> None:
    candidate = make_candidate(db_session)
    response = api_client.patch(
        f"/api/v1/ai/candidates/{candidate.id}/status",
        json={"candidateStatus": "published"},
    )
    assert response.status_code in {404, 405}
