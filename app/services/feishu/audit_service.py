from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from app.config import FEISHU_SKILL_REAL_AUDIT


async def run_skill_audit(video_url: str, product_id: str) -> dict:
    """Run a replaceable audit adapter for Feishu Skill calls.

    Remote URLs use a lightweight mock path so the Skill layer never performs
    OCR, ASR, or frame extraction directly. Local files can opt into the real
    pipeline with FEISHU_SKILL_REAL_AUDIT=1.
    """
    if FEISHU_SKILL_REAL_AUDIT and Path(video_url).exists():
        from app.services.review import run_review

        raw = await run_review(video_url)
    else:
        raw = _mock_review(video_url, product_id)

    return format_skill_report(raw, product_id)


def format_skill_report(raw: dict, requested_product_id: str) -> dict:
    issues = [_reason_to_issue(reason) for reason in raw.get("reasons", [])]
    status = _normalize_status(raw.get("status", "pass"), issues)
    product_id = raw.get("product_id") or requested_product_id or "unknown"
    summary = (
        f"Audit {status} for {product_id}. "
        f"{len(issues)} issue(s) found."
    )

    return {
        "task_id": uuid4().hex,
        "status": status,
        "product_id": product_id,
        "issues": issues,
        "summary": summary,
        "feishu_written": False,
    }


def to_bitable_record(report: dict, video_url: str) -> dict:
    return {
        "task_id": report["task_id"],
        "video_url": video_url,
        "status": report["status"],
        "product_id": report["product_id"],
        "issue_count": len(report["issues"]),
        "issue_types": ", ".join(issue["type"] for issue in report["issues"]),
        "summary": report["summary"],
    }


def _mock_review(video_url: str, product_id: str) -> dict:
    if "clean" in video_url.lower():
        return {"status": "pass", "product_id": product_id, "reasons": []}

    return {
        "status": "fail",
        "product_id": product_id,
        "reasons": [
            {
                "type": "客户要求未体现",
                "detail": "Mock audit found a missing customer requirement.",
                "matched_text": "",
                "correct_text": "Add the required customer claim or scene.",
                "timestamp_sec": 12,
                "source": "规则库",
            }
        ],
    }


def _reason_to_issue(reason: dict) -> dict:
    return {
        "type": _map_issue_type(reason.get("type", "")),
        "time": _format_time(reason.get("timestamp_sec")),
        "source": _map_source(reason.get("source", "")),
        "content": reason.get("detail") or reason.get("matched_text", ""),
        "suggestion": reason.get("correct_text") or "Review and revise the video copy.",
    }


def _normalize_status(status: str, issues: list[dict]) -> str:
    if status in {"fail", "failed", "need_human_review", "warning"}:
        return "failed" if issues else "pass"
    if status == "running":
        return "running"
    return "pass"


def _map_issue_type(value: str) -> str:
    mapping = {
        "typo": "错别字",
        "brand_error": "品牌错误",
        "term_error": "错别字",
        "model_mismatch": "品牌错误",
        "forbidden_claim": "删除项未删除",
        "must_mention": "卖点缺失",
        "delete_item": "删除项未删除",
    }
    return mapping.get(value, value or "客户要求未体现")


def _map_source(value: str) -> str:
    lowered = value.lower()
    if lowered == "ocr":
        return "OCR"
    if lowered == "asr":
        return "ASR"
    if lowered in {"rule_engine", "规则库"}:
        return "规则库"
    if lowered in {"llm", "llm_verifier"}:
        return "LLM"
    return value or "规则库"


def _format_time(timestamp_sec: object) -> str:
    if timestamp_sec is None:
        return "00:00"
    try:
        seconds = int(float(timestamp_sec))
    except (TypeError, ValueError):
        return "00:00"
    return f"{seconds // 60:02d}:{seconds % 60:02d}"
