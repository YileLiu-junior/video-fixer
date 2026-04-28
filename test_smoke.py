"""Smoke test: run review pipeline on a test video and validate V2 output format.

Usage: python test_smoke.py path/to/test_video.mp4
"""
import asyncio
import json
import sys

from app.services.review import run_review


def validate_v2_output(result: dict) -> list[str]:
    errors: list[str] = []

    status = result.get("status")
    if status not in ("pass", "fail", "warning", "need_human_review"):
        errors.append(f"status must be one of pass/fail/warning/need_human_review, got {status!r}")

    if "product_id" not in result:
        errors.append("Missing product_id")
    if "product_confidence" not in result:
        errors.append("Missing product_confidence")
    if "decision_source" not in result:
        errors.append("Missing decision_source")

    decision_source = result.get("decision_source")
    if decision_source not in ("rule_engine", "product_router", "llm_verifier", "human_review"):
        errors.append(f"decision_source unexpected: {decision_source!r}")

    reasons = result.get("reasons", [])
    for i, r in enumerate(reasons):
        for key in ("rule_id", "type", "severity", "action", "detail"):
            if key not in r:
                errors.append(f"reasons[{i}] missing {key}")

    debug = result.get("debug", {})
    for key in ("matched_rules_count", "llm_called", "ambiguous"):
        if key not in debug:
            errors.append(f"debug missing {key}")

    return errors


async def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python test_smoke.py path/to/test_video.mp4")
        sys.exit(1)

    video_path = sys.argv[1]
    result = await run_review(video_path)

    print(json.dumps(result, ensure_ascii=False, indent=2))
    print()

    errors = validate_v2_output(result)
    if errors:
        print("VALIDATION ERRORS:")
        for e in errors:
            print(f"  - {e}")
        sys.exit(1)
    else:
        print("V2 output format validation: OK")
        print(f"Status: {result['status']}")
        print(f"Product: {result.get('product_id', 'N/A')} (confidence: {result.get('product_confidence', 'N/A')})")
        print(f"Decision source: {result['decision_source']}")
        print(f"Reasons: {len(result.get('reasons', []))}")


if __name__ == "__main__":
    asyncio.run(main())
