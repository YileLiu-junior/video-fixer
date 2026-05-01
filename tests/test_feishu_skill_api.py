from fastapi.testclient import TestClient

from app.main import app
from app.routers import feishu_skill


client = TestClient(app)


def test_sync_kb_writes_mock_feishu_knowledge(monkeypatch):
    monkeypatch.setattr(
        feishu_skill,
        "sync_knowledge_from_doc",
        lambda payload: {"products": 1, "rules": 4, "cases": 1, "files": {}},
    )

    response = client.post(
        "/feishu-skill/sync-kb",
        json={"doc_token": "mock_doc_token"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "synced"
    assert body["doc_token"] == "mock_doc_token"
    assert body["synced"]["products"] >= 1
    assert body["synced"]["rules"] >= 1
    assert body["synced"]["cases"] >= 1


def test_audit_video_returns_skill_report_and_mock_writeback():
    response = client.post(
        "/feishu-skill/audit-video",
        json={
            "video_url": "mock://demo-video.mp4",
            "product_id": "M5",
            "doc_token": "mock_report_doc",
            "bitable_app_token": "mock_base_app",
            "table_id": "mock_table",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["task_id"]
    assert body["status"] in {"pass", "failed", "running"}
    assert body["product_id"] == "M5"
    assert isinstance(body["issues"], list)
    assert body["summary"]
    assert body["feishu_written"] is True


def test_upload_video_returns_skill_report_and_mock_writeback():
    response = client.post(
        "/feishu-skill/upload-video",
        data={
            "product_id": "M5",
            "doc_token": "mock_report_doc",
            "bitable_app_token": "mock_base_app",
            "table_id": "mock_table",
        },
        files={"file": ("demo.mp4", b"fake video", "video/mp4")},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["task_id"]
    assert body["product_id"] == "M5"
    assert body["feishu_written"] is True


def test_get_feishu_skill_result_by_task_id():
    audit_response = client.post(
        "/feishu-skill/audit-video",
        json={
            "video_url": "mock://demo-video.mp4",
            "product_id": "85T",
            "doc_token": "mock_report_doc",
            "bitable_app_token": "mock_base_app",
            "table_id": "mock_table",
        },
    )
    task_id = audit_response.json()["task_id"]

    response = client.get(f"/feishu-skill/result/{task_id}")

    assert response.status_code == 200
    body = response.json()
    assert body["task_id"] == task_id
    assert body["status"] in {"pass", "failed", "running"}
    assert body["product_id"] == "85T"
