from app.extractors.base import TextSegment, TextSource
from app.services.text_normalizer import TextNormalizer


def test_normalize_text():
    assert TextNormalizer.normalize("\uff11\uff12\uff13") == "123"
    assert TextNormalizer.normalize("\uff21\uff22\uff23") == "ABC"
    assert TextNormalizer.normalize("test  text") == "test text"
    assert TextNormalizer.normalize("  hello  ") == "hello"
    assert TextNormalizer.normalize("hello\uff0cworld") == "hello,world"


def test_normalize_segments_returns_new_segments():
    segment = TextSegment(
        source=TextSource.OCR,
        text="  \uff21\uff22\uff23  \uff11\uff12\uff13  ",
        timestamp_sec=1.0,
        confidence=0.9,
    )

    normalized_segments = TextNormalizer().normalize_segments([segment])

    assert normalized_segments[0].text == "ABC 123"
    assert segment.text == "  \uff21\uff22\uff23  \uff11\uff12\uff13  "
    assert normalized_segments[0] is not segment
