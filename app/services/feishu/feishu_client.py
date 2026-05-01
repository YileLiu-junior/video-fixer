from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from app.config import FEISHU_APP_ID, FEISHU_APP_SECRET, FEISHU_BASE_URL


MOCK_DOC_CONTENT = {
    "products": [
        {
            "id": "M5",
            "name": "M5",
            "selling_points": ["RO membrane", "quiet operation", "mineralized water"],
            "must_mentions": ["RO membrane"],
            "delete_items": ["old package"],
        }
    ],
    "forbidden_terms": [
        {
            "product_id": "M5",
            "term": "medical grade cure",
            "suggestion": "Use compliant filtering description.",
        }
    ],
    "term_errors": [
        {
            "product_id": "M5",
            "wrong": "RO film",
            "correct": "RO membrane",
        }
    ],
    "error_video_cases": [
        {
            "case_id": "FEISHU_CASE_001",
            "product_id": "M5",
            "video_url": "mock://bad-copy.mp4",
            "description": "Contains a forbidden medical claim.",
            "expected_status": "failed",
        }
    ],
    "customer_rules": [
        {
            "product_id": "M5",
            "requirement": "Mention installation scenario in first 15 seconds.",
        }
    ],
}

MOCK_WRITTEN_DOC_REPORTS: list[dict] = []
MOCK_WRITTEN_BITABLE_RESULTS: list[dict] = []
MOCK_SENT_MESSAGES: list[dict] = []


def get_doc_content(doc_token: str) -> dict:
    """Return mock Feishu document content for later real API replacement."""
    return {
        "doc_token": doc_token,
        "base_url": FEISHU_BASE_URL,
        "app_id_configured": bool(FEISHU_APP_ID),
        "app_secret_configured": bool(FEISHU_APP_SECRET),
        "content": MOCK_DOC_CONTENT,
    }


def get_bitable_records(app_token: str, table_id: str) -> dict:
    """Return mock Feishu bitable records."""
    return {
        "app_token": app_token,
        "table_id": table_id,
        "records": [
            {
                "record_id": "mock_record_001",
                "fields": {
                    "product_id": "M5",
                    "rule_type": "forbidden_term",
                    "content": "medical grade cure",
                },
            }
        ],
    }


def write_doc_report(doc_token: str, report: dict) -> dict:
    """Record a mock report write into a Feishu document."""
    payload = {
        "doc_token": doc_token,
        "report": report,
        "written_at": _now_iso(),
        "report_url": f"mock://feishu/doc/{doc_token}",
    }
    MOCK_WRITTEN_DOC_REPORTS.append(payload)
    return {
        "written": True,
        "doc_token": doc_token,
        "report_url": payload["report_url"],
    }


def write_bitable_result(app_token: str, table_id: str, record: dict) -> dict:
    """Record a mock audit result write into a Feishu bitable."""
    record_id = f"mock_record_{uuid4().hex[:12]}"
    payload = {
        "app_token": app_token,
        "table_id": table_id,
        "record_id": record_id,
        "record": record,
        "written_at": _now_iso(),
    }
    MOCK_WRITTEN_BITABLE_RESULTS.append(payload)
    return {
        "written": True,
        "app_token": app_token,
        "table_id": table_id,
        "record_id": record_id,
    }


def send_message(open_id: str, content: str) -> dict:
    """Record a mock Feishu message send."""
    payload = {
        "open_id": open_id,
        "content": content,
        "sent_at": _now_iso(),
    }
    MOCK_SENT_MESSAGES.append(payload)
    return {"sent": True, "open_id": open_id}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()

