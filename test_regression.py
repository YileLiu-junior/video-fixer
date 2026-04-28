"""Regression tests: load test cases from knowledge/cases/ and run through pipeline.

Usage: python test_regression.py
"""
import json
import sys
from pathlib import Path

from app.services.text_normalizer import TextNormalizer
from app.services.rule_engine import RuleEngine
from app.services.product_router import ProductRouter
from app.services.conflict_checker import ConflictChecker

CASES_DIR = Path("knowledge/cases")


def load_cases(filename: str) -> list[dict]:
    path = CASES_DIR / filename
    if not path.exists():
        print(f"SKIP: {path} not found")
        return []
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def run_case_check(case: dict) -> list[str]:
    errors: list[str] = []
    text = case["ocr_text"]
    case_id = case["case_id"]

    normalizer = TextNormalizer()
    normalized = normalizer.normalize(text)

    rule_engine = RuleEngine()
    rule_hits = rule_engine.evaluate_text(normalized)

    router = ProductRouter()
    route_result = router.route(normalized)
    product_id = route_result.product_id

    conflict_checker = ConflictChecker()
    conflict_hits = conflict_checker.check(product_id, normalized, []) if product_id else []
    all_hits = list(rule_hits) + list(conflict_hits)

    hit_rule_ids = {h.rule_id for h in all_hits}

    if case["expected_status"] == "pass":
        if any(h.action == "fail" for h in all_hits):
            fail_rules = [h.rule_id for h in all_hits if h.action == "fail"]
            errors.append(f"{case_id}: expected pass but got fail rule hits: {fail_rules}")
    else:
        has_fail = any(h.action == "fail" for h in all_hits)
        if not has_fail:
            errors.append(f"{case_id}: expected fail but no fail action rule hit")

        for expected_rule in case.get("expected_rules", []):
            if expected_rule not in hit_rule_ids:
                errors.append(f"{case_id}: expected rule {expected_rule} not triggered (hits: {hit_rule_ids})")

    return errors


def main() -> int:
    passed = 0
    failed = 0

    for filename in ("positive_cases.json", "negative_cases.json", "regression_cases.json"):
        cases = load_cases(filename)
        if not cases:
            continue
        print(f"\n=== {filename} ({len(cases)} cases) ===")
        for case in cases:
            case_id = case["case_id"]
            errors = run_case_check(case)
            if errors:
                failed += 1
                print(f"  FAIL {case_id}: {case['description']}")
                for e in errors:
                    print(f"    - {e}")
            else:
                passed += 1
                print(f"  PASS {case_id}")

    print(f"\n{'='*40}")
    print(f"Total: {passed} passed, {failed} failed")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
