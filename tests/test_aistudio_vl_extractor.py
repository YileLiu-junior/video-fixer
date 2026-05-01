import json
import unittest

from app.extractors.aistudio_vl import parse_jsonl_segments


class AistudioVLOCRExtractorTest(unittest.TestCase):
    def test_parse_jsonl_segments_reads_markdown_text(self):
        jsonl = "\n".join(
            [
                json.dumps(
                    {
                        "layoutParsingResults": [
                            {"markdown": {"text": "第一行文字"}},
                            {"markdown": {"text": "第二行文字"}},
                        ]
                    },
                    ensure_ascii=False,
                ),
                json.dumps({"layoutParsingResults": []}, ensure_ascii=False),
            ]
        )

        segments = parse_jsonl_segments(jsonl, timestamp_sec=12.0)

        self.assertEqual([segment.text for segment in segments], ["第一行文字", "第二行文字"])
        self.assertEqual(segments[0].timestamp_sec, 12.0)
        self.assertEqual(segments[0].confidence, 1.0)
        self.assertIsNone(segments[0].bbox)


if __name__ == "__main__":
    unittest.main()
