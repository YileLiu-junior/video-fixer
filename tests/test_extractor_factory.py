import unittest
import sys
import types
from unittest.mock import patch

from app.extractors.factory import get_text_extractor


class ExtractorFactoryTest(unittest.TestCase):
    def test_paddle_engine_returns_paddle_extractor_without_cloud_key(self):
        fake_module = types.ModuleType("app.extractors.ocr")
        fake_module.OCRExtractor = unittest.mock.Mock()

        with patch.dict(sys.modules, {"app.extractors.ocr": fake_module}):
            extractor = get_text_extractor("paddle")

        self.assertIs(extractor, fake_module.OCRExtractor.return_value)
        fake_module.OCRExtractor.assert_called_once_with()

    def test_unknown_engine_raises_clear_error(self):
        with self.assertRaisesRegex(ValueError, "Unsupported OCR_ENGINE"):
            get_text_extractor("not-real")

    def test_aistudio_vl_engine_returns_aistudio_extractor(self):
        fake_module = types.ModuleType("app.extractors.aistudio_vl")
        fake_module.AistudioVLOCRExtractor = unittest.mock.Mock()

        with patch.dict(sys.modules, {"app.extractors.aistudio_vl": fake_module}):
            extractor = get_text_extractor("aistudio_vl")

        self.assertIs(extractor, fake_module.AistudioVLOCRExtractor.return_value)
        fake_module.AistudioVLOCRExtractor.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
