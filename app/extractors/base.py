from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum


class TextSource(Enum):
    OCR = "ocr"
    ASR = "asr"


@dataclass
class TextSegment:
    source: TextSource
    text: str
    timestamp_sec: float
    confidence: float
    bbox: tuple[float, float, float, float] | None = None
    speaker: str | None = None
    duration_sec: float | None = None


class TextExtractor(ABC):
    @abstractmethod
    async def extract(self, video_path: str) -> list[TextSegment]:
        ...
