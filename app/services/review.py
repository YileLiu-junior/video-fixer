from typing import Any

from app.services.conflict_checker import ConflictChecker
from app.services.llm_verifier import LLMVerifier
from app.services.product_router import ProductRouter
from app.services.rule_engine import RuleEngine, RuleHit
from app.services.text_normalizer import TextNormalizer


VALID_STATUSES = {"pass", "fail", "warning", "need_human_review"}
VALID_DECISION_SOURCES = {
    "rule_engine",
    "product_router",
    "llm_verifier",
    "human_review",
}


async def run_review(video_path: str) -> dict:
    """Run the V2 three-layer video review pipeline."""
    from app.extractors.factory import get_text_extractor

    segments = await get_text_extractor().extract(video_path)

    normalizer = TextNormalizer()
    segments = normalizer.normalize_segments(segments)
    all_text = "\n".join(segment.text for segment in segments if segment.text.strip())

    rule_engine = RuleEngine()
    rule_engine.load_rules()
    rule_hits = rule_engine.evaluate(segments)

    if any(
        hit.action == "fail"
        for hit in rule_hits
        if hit.severity in ("critical", "high")
    ):
        return build_response("fail", None, rule_hits, "rule_engine")

    router = ProductRouter()
    product_result = router.route(all_text)

    conflict_checker = ConflictChecker()
    conflict_hits = conflict_checker.check(product_result.product_id, all_text, segments)
    rule_hits.extend(conflict_hits)

    if any(
        hit.action == "fail"
        for hit in conflict_hits
        if hit.severity in ("critical", "high")
    ):
        return build_response(
            "fail",
            product_result.product_id,
            rule_hits,
            "product_router",
            product_confidence=product_result.confidence,
            ambiguous=bool(product_result.ambiguous_candidates),
            product_candidates=product_result.ambiguous_candidates,
        )

    needs_llm = (
        product_result.product_id is None
        or product_result.confidence < 0.7
        or any(hit.action in ("warn", "info") for hit in rule_hits)
        or bool(conflict_hits)
    )

    if not needs_llm:
        status = "fail" if rule_hits else "pass"
        return build_response(
            status,
            product_result.product_id,
            rule_hits,
            "rule_engine",
            product_confidence=product_result.confidence,
            ambiguous=bool(product_result.ambiguous_candidates),
            product_candidates=product_result.ambiguous_candidates,
        )

    llm_result = await LLMVerifier().verify(segments, product_result, rule_hits)
    return build_response(
        llm_result.status,
        product_result.product_id,
        llm_result.reasons,
        "llm_verifier" if llm_result.llm_called else "rule_engine",
        product_confidence=product_result.confidence,
        llm_called=llm_result.llm_called,
        ambiguous=bool(product_result.ambiguous_candidates),
        product_candidates=product_result.ambiguous_candidates,
    )


def build_response(
    status: str,
    product_id: str | None,
    reasons: list[Any],
    decision_source: str,
    product_confidence: float = 0.0,
    llm_called: bool = False,
    ambiguous: bool = False,
    product_candidates: list[str] | None = None,
) -> dict:
    """Build a V2 review response while preserving existing top-level fields."""
    normalized_reasons = [_reason_to_dict(reason) for reason in reasons]

    return {
        "status": status if status in VALID_STATUSES else "need_human_review",
        "product_id": product_id or "unknown",
        "product_confidence": product_confidence,
        "decision_source": (
            decision_source
            if decision_source in VALID_DECISION_SOURCES
            else "rule_engine"
        ),
        "reasons": normalized_reasons,
        "debug": {
            "matched_rules_count": len(normalized_reasons),
            "llm_called": llm_called,
            "ambiguous": ambiguous,
            "product_candidates": product_candidates or [],
        },
    }


def _reason_to_dict(reason: Any) -> dict:
    if isinstance(reason, dict):
        return {
            "rule_id": reason.get("rule_id", ""),
            "type": reason.get("type") or reason.get("rule_type", ""),
            "severity": reason.get("severity", ""),
            "action": reason.get("action", ""),
            "detail": reason.get("detail", ""),
            "matched_text": reason.get("matched_text", ""),
            "correct_text": reason.get("correct_text"),
            "timestamp_sec": reason.get("timestamp_sec"),
            "source": reason.get("source", ""),
            "bbox": _bbox_to_list(reason.get("bbox")),
        }

    if isinstance(reason, RuleHit):
        return {
            "rule_id": reason.rule_id,
            "type": reason.rule_type,
            "severity": reason.severity,
            "action": reason.action,
            "detail": reason.detail,
            "matched_text": reason.matched_text,
            "correct_text": reason.correct_text,
            "timestamp_sec": reason.timestamp_sec,
            "source": reason.source,
            "bbox": _bbox_to_list(reason.bbox),
        }

    return {
        "rule_id": "unknown",
        "type": "unknown",
        "severity": "",
        "action": "",
        "detail": str(reason),
        "matched_text": "",
        "correct_text": None,
        "timestamp_sec": None,
        "source": "",
        "bbox": None,
    }


def _bbox_to_list(bbox: Any) -> list | None:
    if bbox is None:
        return None
    if isinstance(bbox, list):
        return bbox
    if isinstance(bbox, tuple):
        return list(bbox)
    return bbox
