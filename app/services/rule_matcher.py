from app.extractors.base import TextSegment
from app.knowledge.loader import load_products, load_errors


def detect_product(all_text: str) -> str | None:
    """Auto-detect which product the video is about by matching product names/aliases."""
    products = load_products()
    for product in products["products"]:
        names_to_check = [product["full_name"]] + product["aliases"]
        for name in names_to_check:
            if name in all_text:
                return product["id"]
    return None


def check_brand_errors(all_text: str) -> list[dict]:
    """Check for brand/name errors using the error knowledge base."""
    errors = load_errors()
    reasons = []
    for correct_name, wrong_names in errors.get("brand_errors", {}).items():
        for wrong in wrong_names:
            if wrong in all_text:
                reasons.append({
                    "type": "brand_error",
                    "detail": f"品牌名/产品名错误：\"{wrong}\"应为\"{correct_name}\"",
                    "matched_text": wrong,
                })
    return reasons


def check_term_errors(all_text: str) -> list[dict]:
    """Check for terminology errors using the error knowledge base."""
    errors = load_errors()
    reasons = []
    for correct_term, wrong_terms in errors.get("term_errors", {}).items():
        for wrong in wrong_terms:
            if wrong in all_text:
                reasons.append({
                    "type": "typo",
                    "detail": f"术语错误：\"{wrong}\"应为\"{correct_term}\"",
                    "matched_text": wrong,
                })
    return reasons


def check_forbidden_terms(all_text: str, product_id: str | None) -> list[dict]:
    """Check for forbidden terms specific to the detected product."""
    if product_id is None:
        return []
    products = load_products()
    reasons = []
    for product in products["products"]:
        if product["id"] != product_id:
            continue
        forbidden = list(product["rules"].get("forbidden_claims", []))
        naming = product["rules"].get("naming", {})
        forbidden += naming.get("forbidden_terms", [])
        for term in forbidden:
            if term in all_text:
                reasons.append({
                    "type": "typo" if term in naming.get("forbidden_terms", []) else "model_mismatch",
                    "detail": f"包含违规表述：\"{term}\"",
                    "matched_text": term,
                })
    return reasons


def run_rule_match(all_text: str) -> tuple[str | None, list[dict]]:
    """Run all rule-based checks. Returns (detected_product_id, list_of_reasons)."""
    product_id = detect_product(all_text)
    reasons = []
    reasons.extend(check_brand_errors(all_text))
    reasons.extend(check_term_errors(all_text))
    if product_id:
        reasons.extend(check_forbidden_terms(all_text, product_id))
    return product_id, reasons
