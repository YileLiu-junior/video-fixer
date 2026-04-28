from app.extractors.base import TextSegment, TextSource
from app.services.conflict_checker import ConflictChecker
from app.services.rule_engine import RuleHit


def segment(text: str) -> TextSegment:
    return TextSegment(
        source=TextSource.OCR,
        text=text,
        timestamp_sec=12.5,
        confidence=0.9,
        bbox=(1, 2, 3, 4),
    )


def test_85t_text_with_ro_membrane_hits_conflict():
    text = "85T 产品介绍，不应出现 RO膜 卖点"
    hits = ConflictChecker().check("85T", text, [segment(text)])

    assert len(hits) == 1
    assert isinstance(hits[0], RuleHit)
    assert hits[0].rule_id == "model_mismatch_85t_contains_m5_points"
    assert hits[0].rule_type == "model_mismatch"
    assert hits[0].severity == "high"
    assert hits[0].action == "fail"
    assert hits[0].matched_text == "RO膜"
    assert "RO膜" in hits[0].detail
    assert hits[0].timestamp_sec == 12.5
    assert hits[0].source == "ocr"
    assert hits[0].bbox == (1, 2, 3, 4)


def test_m5_text_with_anti_gravity_hits_conflict():
    text = "M5 产品介绍，不应出现 反重力 结构卖点"
    hits = ConflictChecker().check("M5", text, [segment(text)])

    assert len(hits) == 1
    assert hits[0].rule_id == "model_mismatch_m5_contains_prefilter_points"
    assert hits[0].rule_type == "model_mismatch"
    assert hits[0].matched_text == "反重力"
    assert "反重力" in hits[0].detail


def test_85t_clean_text_returns_empty_list():
    text = "85T 纯正文本，介绍反冲洗和矿化相关内容，没有其他机型独有卖点"
    hits = ConflictChecker().check("85T", text, [segment(text)])

    assert hits == []
