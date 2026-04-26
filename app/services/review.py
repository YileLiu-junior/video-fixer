import json

from app.extractors.ocr import OCRExtractor
from app.knowledge.loader import load_products, load_errors
from app.services.rule_matcher import run_rule_match
from app.services.llm_judge import llm_judge


def _merge_segments(segments: list) -> str:
    """Merge all text segments into a single deduplicated string."""
    seen = set()
    parts = []
    for seg in segments:
        text = seg.text.strip()
        if text and text not in seen:
            seen.add(text)
            parts.append(text)
    return "\n".join(parts)


async def run_review(video_path: str) -> dict:
    """Run full review pipeline on a video file."""
    # Step 1: Extract text via OCR
    extractor = OCRExtractor()
    segments = await extractor.extract(video_path)
    all_text = _merge_segments(segments)

    # Step 2: Rule-based pre-check (Stage 1)
    product_id, rule_reasons = run_rule_match(all_text)

    # If rule matcher found definitive brand errors, skip LLM
    has_definitive_brand_error = any(
        r["type"] == "brand_error" for r in rule_reasons
    )
    if has_definitive_brand_error:
        return {
            "status": "fail",
            "product_id": product_id,
            "reasons": rule_reasons,
        }

    # Step 3: LLM final judgment (Stage 2)
    products_json = json.dumps(load_products(), ensure_ascii=False, indent=2)
    errors_json = json.dumps(load_errors(), ensure_ascii=False, indent=2)
    llm_reasons = await llm_judge(all_text, product_id, products_json, errors_json)

    all_reasons = rule_reasons + llm_reasons

    if not all_reasons:
        return {
            "status": "pass",
            "product_id": product_id,
            "reasons": [],
        }

    return {
        "status": "fail",
        "product_id": product_id,
        "reasons": all_reasons,
    }
